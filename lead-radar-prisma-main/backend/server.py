import logging
import os

from fastapi import FastAPI
from starlette.middleware.cors import CORSMiddleware

from monitor import db as dbmod
from monitor.config import settings, validate_required
from monitor.jobs import scheduler
from monitor.routes.endpoints import api, inicializar, publico
from monitor.services.datacrazy import datacrazy
from monitor.utils.logjson import SemQueryStringFilter, log

logging.basicConfig(level=logging.INFO, format="%(message)s")
logging.getLogger("uvicorn.access").addFilter(SemQueryStringFilter())
logging.getLogger("httpx").setLevel(logging.WARNING)

validate_required(settings)

app = FastAPI(title="Prisma Lead Monitor")
app.include_router(publico)
app.include_router(api)
app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=[o.strip() for o in os.environ.get("CORS_ORIGINS", "*").split(",")],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
async def startup():
    await inicializar()
    if not os.environ.get("VERCEL"):
        scheduler.iniciar()
    faltando = [n for n, ok in (("OPENAI_API_KEY", settings.openai_configurada),
                                ("EVOLUTION_API_URL/KEY/INSTANCE/GESTOR_WHATSAPP", settings.evolution_configurada),
                                ("DATACRAZY_API_TOKEN", settings.datacrazy_configurado)) if not ok]
    if faltando:
        log("warning", "integracoes_nao_configuradas", faltando=faltando)


@app.on_event("shutdown")
async def shutdown():
    scheduler.parar()
    await datacrazy.fechar()
    dbmod.client.close()
    log("info", "encerrado")
