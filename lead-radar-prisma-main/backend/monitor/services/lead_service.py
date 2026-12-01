import time
from datetime import datetime, timezone

from pymongo.errors import DuplicateKeyError, PyMongoError

from monitor import db as dbmod
from monitor.config import Runtime, settings
from monitor.models import Evento, Lead
from monitor.services.datacrazy import DataCrazyErro, datacrazy
from monitor.services.normalizer import normalizar_evento
from monitor.services.primeira_etapa import is_primeira_etapa
from monitor.utils.logjson import log

STATUS_FINAIS = ("won", "lost")


async def _enriquecer(n: dict) -> None:
    if not datacrazy.configurado:
        return
    try:
        precisa_indice = settings.primeira_etapa_usar_indice_zero and n["etapaIndex"] is None
        if n["etapaId"] and (not n["etapaNome"] or precisa_indice or not n["pipelineId"]):
            info = (await datacrazy.mapa_etapas()).get(n["etapaId"])
            if info:
                n["etapaNome"] = n["etapaNome"] or info["name"]
                n["etapaIndex"] = info["index"] if n["etapaIndex"] is None else n["etapaIndex"]
                n["pipelineId"] = n["pipelineId"] or info["pipelineId"]
        if n["vendedorId"] and not n["vendedorNome"]:
            n["vendedorNome"] = await datacrazy.nome_atendente(n["vendedorId"])
        if n["datacrazyLeadId"] and (not n["nome"] or not n["telefone"] or (not n["vendedorNome"] and not n["vendedorId"])):
            lead = await datacrazy.lead(n["datacrazyLeadId"])
            n["nome"] = n["nome"] or lead.get("name")
            n["telefone"] = n["telefone"] or lead.get("rawPhone") or lead.get("phone")
            if not n["vendedorNome"] and isinstance(lead.get("attendant"), dict):
                n["vendedorNome"] = lead["attendant"].get("name")
    except (DataCrazyErro, Exception) as exc:  # tolerância: segue com o que o evento trouxe
        log("warning", "enriquecimento_falhou", id=n["datacrazyId"], erro=str(exc)[:200])


def _primeira(n: dict) -> bool:
    info = {"index": n["etapaIndex"], "pipelineId": n["pipelineId"]} if n["etapaIndex"] is not None else None
    return is_primeira_etapa(n["etapaId"], n["etapaNome"], info, Runtime.ids(), Runtime.nomes(),
                             settings.primeira_etapa_usar_indice_zero, Runtime.pipelines())


async def _aplicar(n: dict, agora: datetime, somente_criar: bool) -> tuple[str, str]:
    leads = dbmod.db.leads
    existente = Lead.from_mongo(await leads.find_one({"datacrazyId": n["datacrazyId"]}))
    tem_etapa = bool(n["etapaId"] or n["etapaNome"])
    status = n["status"] if n["status"] in ("in_process", "won", "lost") else None
    movido_em = n["lastMovedAt"] if somente_criar and n["lastMovedAt"] else agora

    if existente is None:
        if tem_etapa:
            primeira = _primeira(n)
        elif n["evento"] == "criacao" or somente_criar:
            primeira = True
            log("warning", "criacao_sem_etapa", id=n["datacrazyId"], acao="assumida primeira etapa")
        else:
            primeira = False
            log("warning", "atualizacao_sem_etapa_lead_desconhecido", id=n["datacrazyId"])
        if status in STATUS_FINAIS:
            primeira = False
        criado = n["createdAt"]
        entrou = criado if criado and criado <= agora else agora
        lead = Lead(
            datacrazyId=n["datacrazyId"], datacrazyLeadId=n["datacrazyLeadId"], nome=n["nome"],
            telefone=n["telefone"], etapaAtual=n["etapaNome"], etapaAtualId=n["etapaId"],
            isPrimeiraEtapa=primeira, statusNegocio=status,
            vendedorResponsavel=n["vendedorNome"] or "Sem vendedor", vendedorId=n["vendedorId"],
            entrouEm=entrou, ultimaMovimentacaoEm=movido_em, origem=n.get("origem"),
            valor=n["valor"], ganhoEm=movido_em if status == "won" else None,
        )
        await leads.insert_one(lead.to_mongo())
        return "criado", "lead novo" + ("" if tem_etapa else " (sem etapa: assumida a primeira)")

    if somente_criar:
        return "ja_existia", "lead já gravado (modo somente criar)"

    s: dict = {"ultimaMovimentacaoEm": agora}
    for campo, chave in (("datacrazyLeadId", "datacrazyLeadId"), ("nome", "nome"), ("telefone", "telefone"),
                         ("vendedorResponsavel", "vendedorNome"), ("vendedorId", "vendedorId")):
        if n[chave]:
            s[campo] = n[chave]
    if status:
        s["statusNegocio"] = status
        if status == "won" and existente.statusNegocio != "won":
            s["ganhoEm"] = agora
        elif status != "won":
            s["ganhoEm"] = None
    if n["valor"] is not None:
        s["valor"] = n["valor"]
    primeira = existente.isPrimeiraEtapa
    if tem_etapa:
        nova_etapa = n["etapaNome"] or existente.etapaAtual
        if (n["etapaId"] and n["etapaId"] != existente.etapaAtualId) or (nova_etapa != existente.etapaAtual):
            s["etapaAnterior"] = existente.etapaAtual
        s["etapaAtual"] = nova_etapa
        if n["etapaId"]:
            s["etapaAtualId"] = n["etapaId"]
        primeira = _primeira({**n, "etapaNome": nova_etapa})
    if status in STATUS_FINAIS:
        primeira = False
    s["isPrimeiraEtapa"] = primeira
    if existente.isPrimeiraEtapa and not primeira:
        s["saiuPrimeiraEtapaEm"] = agora
    elif primeira:
        s["saiuPrimeiraEtapaEm"] = None
        if not existente.isPrimeiraEtapa:
            s["entrouEm"] = agora
    await leads.update_one({"datacrazyId": n["datacrazyId"]}, {"$set": s})
    motivo = "saiu da primeira etapa" if existente.isPrimeiraEtapa and not primeira else (
        "voltou para a primeira etapa" if primeira and not existente.isPrimeiraEtapa else "campos atualizados")
    return "atualizado", motivo


async def processar_evento(payload: dict, origem: str = "webhook", somente_criar: bool = False) -> dict:
    """Upsert idempotente de um evento. Retorna {resultado, motivo, id, infra}."""
    inicio = time.monotonic()
    if not isinstance(payload, dict):
        return {"resultado": "ignorado", "motivo": "evento não é um objeto JSON", "id": None, "infra": False}
    n = normalizar_evento(payload)
    n["origem"] = origem
    if not n["datacrazyId"]:
        log("warning", "evento_sem_id", origem=origem, tipoOriginal=n["eventoOriginal"])
        return {"resultado": "ignorado", "motivo": "payload sem id", "id": None, "infra": False}
    agora = datetime.now(timezone.utc)
    try:
        if n["evento"] == "exclusao":
            r = await dbmod.db.leads.delete_one({"datacrazyId": n["datacrazyId"]})
            resultado, motivo = ("removido", "evento de exclusão") if r.deleted_count else ("ignorado", "exclusão de lead inexistente")
        else:
            await _enriquecer(n)
            try:
                resultado, motivo = await _aplicar(n, agora, somente_criar)
            except DuplicateKeyError:
                resultado, motivo = await _aplicar(n, agora, somente_criar)
        infra = False
    except PyMongoError as exc:
        resultado, motivo, infra = "erro", f"banco de dados: {exc.__class__.__name__}", True
    except Exception as exc:
        resultado, motivo, infra = "erro", str(exc)[:200], False
    log("info" if resultado != "erro" else "error", "evento_processado", origem=origem, tipo=n["evento"],
        id=n["datacrazyId"], status=resultado, motivo=motivo, ms=int((time.monotonic() - inicio) * 1000))
    return {"resultado": resultado, "motivo": motivo, "id": n["datacrazyId"], "infra": infra}


async def registrar_evento(payload, resultado: str, motivo: str, datacrazy_id) -> None:
    try:
        ev = Evento(recebidoEm=datetime.now(timezone.utc), payload=payload, resultado=resultado,
                    motivo=motivo, datacrazyId=datacrazy_id)
        col = dbmod.db.eventos
        await col.insert_one(ev.to_mongo())
        antigo = await col.find({}, {"_id": 1}).sort("recebidoEm", -1).skip(50).limit(1).to_list(1)
        if antigo:
            ref = await col.find_one({"_id": antigo[0]["_id"]})
            await col.delete_many({"recebidoEm": {"$lte": ref["recebidoEm"]}})
    except PyMongoError as exc:
        log("error", "registrar_evento_falhou", erro=str(exc)[:200])
