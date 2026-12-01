from datetime import datetime, timedelta, timezone

from monitor import db as dbmod
from monitor.config import settings
from monitor.services.datacrazy import datacrazy
from monitor.services.lead_service import processar_evento
from monitor.services.sync import _payload_negocio
from monitor.utils.logjson import log


async def executar_polling() -> dict:
    agora = datetime.now(timezone.utc)
    estado = await dbmod.db.configuracoes.find_one({"_id": "polling"}) or {}
    ultima = estado.get("ultimaExecucao") or (agora - timedelta(minutes=settings.polling_intervalo_min))
    desde = (ultima - timedelta(minutes=1)).isoformat().replace("+00:00", "Z")
    processados, erros, erro_geral = 0, 0, None
    try:
        async for b in datacrazy.listar_negocios({"status": "in_process", "lastMovedAfter": desde},
                                                 settings.sync_page_size):
            r = await processar_evento(_payload_negocio({**b, "status": b.get("status")}) | {"event": "polling"},
                                       "polling")
            processados += 1
            erros += r["resultado"] == "erro"
    except Exception as exc:
        erro_geral = str(exc)[:300]
        log("error", "polling_erro", erro=erro_geral)
    await dbmod.db.configuracoes.update_one(
        {"_id": "polling"},
        {"$set": {"ultimaExecucao": agora if erro_geral is None else ultima, "ultimaTentativa": agora,
                  "processados": processados, "erros": erros, "ultimoErro": erro_geral}}, upsert=True)
    log("info", "polling_concluido", processados=processados, erros=erros)
    return {"processados": processados, "erros": erros, "erro": erro_geral}
