from motor.motor_asyncio import AsyncIOMotorClient
from pymongo import ASCENDING, DESCENDING, IndexModel

from monitor.config import settings
from monitor.utils.logjson import log

client = AsyncIOMotorClient(settings.mongo_url, tz_aware=True) if settings.mongo_url else None
db = client[settings.db_name] if client is not None and settings.db_name else None


def indexes() -> dict[str, list[IndexModel]]:
    return {
        "leads": [
            IndexModel([("datacrazyId", ASCENDING)], name="datacrazyId_unique", unique=True),
            IndexModel([("ultimaMovimentacaoEm", ASCENDING)], name="ttl_ultimaMovimentacao",
                       expireAfterSeconds=settings.lead_ttl_dias * 86400),
            IndexModel([("isPrimeiraEtapa", ASCENDING), ("entrouEm", ASCENDING)], name="primeira_entrou"),
            IndexModel([("entrouEm", ASCENDING)], name="entrouEm"),
            IndexModel([("saiuPrimeiraEtapaEm", ASCENDING)], name="saiuPrimeiraEtapaEm"),
        ],
        "varreduras": [IndexModel([("iniciadaEm", DESCENDING)], name="iniciadaEm_desc")],
        "eventos": [IndexModel([("recebidoEm", DESCENDING)], name="recebidoEm_desc")],
    }


async def ensure_indexes() -> None:
    for collection, models in indexes().items():
        for model in models:
            try:
                await db[collection].create_indexes([model])
            except Exception as exc:
                if model.document["name"] == "ttl_ultimaMovimentacao":
                    try:
                        await db.command("collMod", collection, index={
                            "name": "ttl_ultimaMovimentacao",
                            "expireAfterSeconds": model.document["expireAfterSeconds"]})
                        continue
                    except Exception as exc2:
                        exc = exc2
                log("error", "ensure_indexes", colecao=collection, indice=model.document["name"], erro=str(exc))
