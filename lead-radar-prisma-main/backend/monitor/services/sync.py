import asyncio
from datetime import datetime, timedelta, timezone

from monitor import db as dbmod
from monitor.config import Runtime, settings
from monitor.services.datacrazy import datacrazy
from monitor.services.lead_service import processar_evento
from monitor.services.primeira_etapa import is_primeira_etapa
from monitor.utils.logjson import log

LOTE = 5


async def primeiras_etapas() -> dict[str, dict]:
    mapa = await datacrazy.mapa_etapas()
    pipelines = Runtime.pipelines()
    out = {}
    for sid, info in mapa.items():
        if pipelines and info["pipelineId"] not in pipelines:
            continue
        if is_primeira_etapa(sid, info["name"], info, Runtime.ids(), Runtime.nomes(),
                             settings.primeira_etapa_usar_indice_zero, pipelines):
            out[sid] = info
    return out


def _payload_negocio(b: dict) -> dict:
    return {"event": "sync", "businessId": b.get("id"), "leadId": b.get("leadId"), "stageId": b.get("stageId"),
            "attendantId": b.get("attendantId"), "status": b.get("status"), "createdAt": b.get("createdAt"),
            "lastMovedAt": b.get("lastMovedAt"), "pipelineId": b.get("pipelineId"), "total": b.get("total")}


async def _status(**campos) -> None:
    await dbmod.db.configuracoes.update_one({"_id": "sync"}, {"$set": campos}, upsert=True)


async def executar_sync() -> dict:
    inicio = datetime.now(timezone.utc)
    await _status(rodando=True, iniciadoEm=inicio, finalizadoEm=None, criados=0, jaExistiam=0, erros=0,
                  analisados=0, erro=None)
    contagem = {"criados": 0, "jaExistiam": 0, "erros": 0, "analisados": 0}
    try:
        etapas = await primeiras_etapas()
        if not etapas:
            raise RuntimeError("Nenhuma primeira etapa identificada. Use o Assistente de configuração.")
        desde = (inicio - timedelta(days=settings.sync_dias)).isoformat().replace("+00:00", "Z")
        filtros = {"status": "in_process", "createdAtGreaterOrEqual": desde}
        lote: list[dict] = []

        async def processar_lote():
            resultados = await asyncio.gather(*(processar_evento(_payload_negocio(b), "sync", somente_criar=True)
                                                for b in lote))
            for r in resultados:
                chave = {"criado": "criados", "ja_existia": "jaExistiam"}.get(r["resultado"], "erros")
                contagem[chave] += 1
            lote.clear()
            await _status(**contagem)

        async for b in datacrazy.listar_negocios(filtros, settings.sync_page_size):
            contagem["analisados"] += 1
            if str(b.get("stageId")) not in etapas:
                continue
            lote.append(b)
            if len(lote) >= LOTE:
                await processar_lote()
        if lote:
            await processar_lote()
        await _status(rodando=False, finalizadoEm=datetime.now(timezone.utc), **contagem)
        log("info", "sync_concluido", **contagem)
        return {"ok": True, **contagem}
    except Exception as exc:
        await _status(rodando=False, finalizadoEm=datetime.now(timezone.utc), erro=str(exc)[:300], **contagem)
        log("error", "sync_erro", erro=str(exc)[:300], **contagem)
        return {"ok": False, "erro": str(exc)[:300], **contagem}
