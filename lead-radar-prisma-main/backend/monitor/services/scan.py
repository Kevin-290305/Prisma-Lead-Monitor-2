import time
from datetime import datetime, timedelta, timezone

from pymongo import ReturnDocument
from pymongo.errors import DuplicateKeyError

from monitor import db as dbmod
from monitor.config import settings
from monitor.models import Varredura
from monitor.services.evolution import enviar_whatsapp
from monitor.services.openai_service import gerar_relatorio_ia
from monitor.services.report import coletar_dados, mensagem_padrao, relatorio_template
from monitor.utils.horario import dentro_horario_comercial
from monitor.utils.logjson import log

LOCK_TTL = timedelta(minutes=10)


async def _adquirir_trava() -> bool:
    agora = datetime.now(timezone.utc)
    try:
        doc = await dbmod.db.travas.find_one_and_update(
            {"_id": "varredura", "$or": [{"ate": {"$lt": agora}}, {"ate": None}]},
            {"$set": {"ate": agora + LOCK_TTL}}, upsert=True, return_document=ReturnDocument.AFTER)
        return doc is not None
    except DuplicateKeyError:
        return False


async def _liberar_trava() -> None:
    await dbmod.db.travas.update_one({"_id": "varredura"}, {"$set": {"ate": None}})


def em_horario_comercial(agora: datetime) -> bool:
    return dentro_horario_comercial(agora, settings.horario_comercial_ativo, settings.horario_comercial_inicio,
                                    settings.horario_comercial_fim, settings.horario_comercial_dias, settings.timezone)


async def _salvar(v: Varredura) -> dict:
    r = await dbmod.db.varreduras.insert_one(v.to_mongo())
    v.id = str(r.inserted_id)
    return v.to_api()


async def executar_varredura(gatilho: str = "cron", force: bool = False) -> dict:
    inicio = time.monotonic()
    agora = datetime.now(timezone.utc)
    if not force and not em_horario_comercial(agora):
        log("info", "varredura_ignorada", gatilho=gatilho, motivo="fora do horário comercial")
        return await _salvar(Varredura(iniciadaEm=agora, gatilho=gatilho, force=force, status="ignorada",
                                       motivo="fora do horário comercial"))
    if not await _adquirir_trava():
        log("warning", "varredura_em_andamento", gatilho=gatilho)
        return {"status": "em_andamento", "motivo": "já existe uma varredura em execução"}
    try:
        dados = await coletar_dados(agora)
        totais = {"criticos": dados["criticos"]["total"], "novos": dados["novos"]["total"],
                  "avancos": dados["avancos"]["total"]}
        erro_ia = None
        if totais["criticos"] == 0 and totais["novos"] == 0:
            texto, origem = mensagem_padrao(dados), "padrao"
        else:
            try:
                texto, origem = await gerar_relatorio_ia(dados), "ia"
            except Exception as exc:
                erro_ia = f"{exc.__class__.__name__}: {str(exc)[:200]}"
                log("warning", "ia_fallback_template", erro=erro_ia)
                texto, origem = relatorio_template(dados), "template"
        status_envio, detalhes = await enviar_whatsapp(texto)
        v = Varredura(iniciadaEm=agora, gatilho=gatilho, force=force, status="concluida", totais=totais,
                      origemTexto=origem, statusEnvio=status_envio, envioDetalhes=detalhes, mensagem=texto,
                      erroIA=erro_ia, duracaoMs=int((time.monotonic() - inicio) * 1000))
        log("info", "varredura_concluida", gatilho=gatilho, origem=origem, envio=status_envio, **totais,
            ms=v.duracaoMs)
        return await _salvar(v)
    except Exception as exc:
        log("error", "varredura_erro", gatilho=gatilho, erro=str(exc)[:300])
        return await _salvar(Varredura(iniciadaEm=agora, gatilho=gatilho, force=force, status="erro",
                                       motivo=str(exc)[:300], duracaoMs=int((time.monotonic() - inicio) * 1000)))
    finally:
        await _liberar_trava()
