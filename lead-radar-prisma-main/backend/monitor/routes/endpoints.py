import asyncio
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from monitor import db as dbmod
from monitor.config import Runtime, settings
from monitor.jobs.scheduler import proxima_varredura, reagendar
from monitor.services import ajustes as ajustes_svc
from monitor.middlewares.auth import exigir_api_ou_painel, exigir_painel, igual, login, verificar_segredo_webhook
from monitor.models import Evento, Lead, Varredura
from monitor.services.datacrazy import DataCrazyErro, datacrazy
from monitor.services.lead_service import processar_evento, registrar_evento
from monitor.services.polling import executar_polling
from monitor.services.report import coletar_dados, filtros
from monitor.services.scan import em_horario_comercial, executar_varredura
from monitor.services.sync import executar_sync
from monitor.utils.logjson import log
from monitor.utils.text import formatar_duracao

GUIA_PATH = Path(__file__).resolve().parent.parent.parent / "GUIA.md"
GUIA_ENSINO_PATH = GUIA_PATH.with_name("GUIA_SISTEMA.md")
_estado = {"indices": False, "runtime_em": 0.0}


async def inicializar() -> None:
    """Inicialização preguiçosa (serverless/Vercel): índices uma vez, config do assistente a cada 60 s."""
    if not _estado["indices"]:
        await dbmod.ensure_indexes()
        _estado["indices"] = True
    if time.monotonic() - _estado["runtime_em"] > 60:
        await carregar_runtime()
        _estado["runtime_em"] = time.monotonic()


publico = APIRouter(dependencies=[Depends(inicializar)])
api = APIRouter(prefix="/api", dependencies=[Depends(inicializar)])
_tarefas: set[asyncio.Task] = set()


def _em_segundo_plano(coro) -> None:
    t = asyncio.create_task(coro)
    _tarefas.add(t)
    t.add_done_callback(_tarefas.discard)


@publico.get("/health")
@api.get("/health")
async def health():
    try:
        await dbmod.db.command("ping")
        banco = "ok"
    except Exception:
        banco = "erro"
    return {"status": "ok" if banco == "ok" else "degradado", "banco": banco,
            "hora": datetime.now(timezone.utc).isoformat()}


@publico.post("/webhook/datacrazy")
@api.post("/webhook/datacrazy")
async def webhook(request: Request, _=Depends(verificar_segredo_webhook)):
    inicio = time.monotonic()
    try:
        corpo = await request.json()
    except Exception:
        log("warning", "webhook_json_invalido")
        await registrar_evento(None, "ignorado", "corpo não é JSON válido", None)
        return {"ok": True, "processados": 0, "resultados": []}
    eventos = corpo if isinstance(corpo, list) else [corpo]
    resultados = []
    for ev in eventos:
        r = await processar_evento(ev, "webhook")
        await registrar_evento(ev, r["resultado"], r["motivo"], r["id"])
        resultados.append(r)
    ms = int((time.monotonic() - inicio) * 1000)
    log("info", "webhook_recebido", eventos=len(eventos), ms=ms,
        resultados=[{"id": r["id"], "status": r["resultado"]} for r in resultados])
    saida = [{"id": r["id"], "resultado": r["resultado"], "motivo": r["motivo"]} for r in resultados]
    if resultados and all(r["infra"] for r in resultados):
        return JSONResponse(status_code=500, content={"ok": False, "resultados": saida})
    return {"ok": True, "processados": len(resultados), "resultados": saida}


class LoginIn(BaseModel):
    usuario: str
    senha: str


@api.post("/auth/login")
async def auth_login(body: LoginIn, request: Request):
    return {"token": login(request, body.usuario, body.senha), "usuario": settings.painel_usuario}


@api.get("/auth/me", dependencies=[Depends(exigir_painel)])
async def auth_me():
    return {"usuario": settings.painel_usuario}


async def _status_polling() -> dict:
    p = await dbmod.db.configuracoes.find_one({"_id": "polling"}) or {}
    return {"ativo": settings.polling_enabled, "intervaloMin": settings.polling_intervalo_min,
            "ultimaExecucao": p.get("ultimaTentativa"), "processados": p.get("processados", 0),
            "erros": p.get("erros", 0), "ultimoErro": p.get("ultimoErro")}


@api.get("/dashboard", dependencies=[Depends(exigir_painel)])
async def dashboard():
    agora = datetime.now(timezone.utc)
    dados = await coletar_dados(agora, limite=100)
    docs = await dbmod.db.leads.find(filtros(agora)["avancos"]).sort("saiuPrimeiraEtapaEm", -1).limit(50).to_list(50)
    avancos = []
    for d in docs:
        lead = Lead.from_mongo(d)
        avancos.append({"id": lead.datacrazyId, "nome": lead.nome or "(sem nome)", "telefone": lead.telefone or "-",
                        "vendedor": lead.vendedorResponsavel, "de": lead.etapaAnterior, "para": lead.etapaAtual,
                        "status": lead.statusNegocio,
                        "ha": formatar_duracao((agora - lead.saiuPrimeiraEtapaEm).total_seconds() / 60)})
    dados["avancos"]["leads"] = avancos
    ultima = await dbmod.db.varreduras.find_one({"mensagem": {"$ne": None}}, sort=[("iniciadaEm", -1)])
    dados["ultimaVarredura"] = Varredura.from_mongo(ultima).to_api() if ultima else None
    dados["totalLeads"] = await dbmod.db.leads.count_documents({})
    dados["polling"] = await _status_polling()
    dados["proximaVarredura"] = proxima_varredura()
    dados["emHorarioComercial"] = em_horario_comercial(agora)
    dados["horario"] = {"ativo": settings.horario_comercial_ativo, "inicio": settings.horario_comercial_inicio,
                        "fim": settings.horario_comercial_fim, "dias": settings.horario_comercial_dias}
    dados["intervaloMin"] = ajustes_svc.intervalo_atual()
    dados["cronAtivo"] = settings.cron_enabled
    return dados


def _data(v: str, campo: str):
    try:
        return datetime.strptime(v, "%Y-%m-%d").date()
    except ValueError:
        raise HTTPException(status_code=422, detail=f"{campo} inválido (use AAAA-MM-DD)")


@api.get("/faturamento", dependencies=[Depends(exigir_painel)])
async def faturamento(dias: int = Query(30, ge=1, le=90), inicio: str | None = None, fim: str | None = None):
    tz = settings.timezone
    zona = ZoneInfo(tz)
    hoje = datetime.now(timezone.utc).astimezone(zona).date()
    if inicio:
        d_ini = _data(inicio, "inicio")
        d_fim = _data(fim, "fim") if fim else d_ini
        if d_fim < d_ini:
            raise HTTPException(status_code=422, detail="a data final deve ser igual ou depois da inicial")
        if (d_fim - d_ini).days > 365:
            raise HTTPException(status_code=422, detail="período máximo de 366 dias")
    else:
        d_fim, d_ini = hoje, hoje - timedelta(days=dias - 1)
    ini_utc = datetime.combine(d_ini, datetime.min.time(), zona).astimezone(timezone.utc)
    fim_utc = datetime.combine(d_fim + timedelta(days=1), datetime.min.time(), zona).astimezone(timezone.utc)
    data_ganho = {"$ifNull": ["$ganhoEm", "$ultimaMovimentacaoEm"]}
    por_dia = {}
    async for g in dbmod.db.leads.aggregate([
        {"$match": {"statusNegocio": "won"}},
        {"$addFields": {"_dg": data_ganho}},
        {"$match": {"_dg": {"$gte": ini_utc, "$lt": fim_utc}}},
        {"$group": {"_id": {"$dateToString": {"format": "%Y-%m-%d", "date": "$_dg", "timezone": tz}},
                    "valor": {"$sum": {"$ifNull": ["$valor", 0]}}, "ganhos": {"$sum": 1}}},
    ]):
        por_dia[g["_id"]] = g
    serie = []
    for i in range((d_fim - d_ini).days + 1):
        d = (d_ini + timedelta(days=i)).isoformat()
        g = por_dia.get(d, {})
        serie.append({"data": d, "valor": round(g.get("valor", 0), 2), "ganhos": g.get("ganhos", 0)})
    total = sum(p["valor"] for p in serie)
    ganhos = sum(p["ganhos"] for p in serie)
    aberto = await dbmod.db.leads.aggregate([
        {"$match": {"statusNegocio": {"$nin": ["won", "lost"]}, "valor": {"$gt": 0}}},
        {"$group": {"_id": None, "valor": {"$sum": "$valor"}, "qtd": {"$sum": 1}}},
    ]).to_list(1)
    return {"dias": len(serie), "inicio": d_ini.isoformat(), "fim": d_fim.isoformat(), "serie": serie,
            "totalFaturado": round(total, 2), "negociosGanhos": ganhos,
            "ticketMedio": round(total / ganhos, 2) if ganhos else 0,
            "emNegociacao": round(aberto[0]["valor"], 2) if aberto else 0,
            "negociosAbertosComValor": aberto[0]["qtd"] if aberto else 0}


@api.get("/varreduras", dependencies=[Depends(exigir_painel)])
async def listar_varreduras(limit: int = Query(50, ge=1, le=200)):
    docs = await dbmod.db.varreduras.find().sort("iniciadaEm", -1).limit(limit).to_list(limit)
    return [Varredura.from_mongo(d).to_api() for d in docs]


@api.post("/executar-varredura")
async def executar(force: bool = False, async_: bool = Query(False, alias="async"),
                   origem: str = Depends(exigir_api_ou_painel)):
    gatilho = "manual"
    if async_:
        _em_segundo_plano(executar_varredura(gatilho=gatilho, force=force))
        return JSONResponse(status_code=202, content={"status": "aceito", "mensagem": "varredura iniciada em segundo plano"})
    r = await executar_varredura(gatilho=gatilho, force=force)
    if r.get("status") == "em_andamento":
        return JSONResponse(status_code=409, content=r)
    return r


def _exigir_cron(request: Request) -> None:
    auth = request.headers.get("authorization", "")
    token = auth[7:].strip() if auth.lower().startswith("bearer ") else ""
    if not (igual(token, settings.cron_secret) or igual(token, settings.api_bearer_token)):
        raise HTTPException(status_code=401, detail="Bearer token inválido")


@api.get("/cron/varredura", dependencies=[Depends(_exigir_cron)])
async def cron_varredura():
    return await executar_varredura(gatilho="cron")


@api.get("/cron/polling", dependencies=[Depends(_exigir_cron)])
async def cron_polling():
    if not settings.polling_enabled:
        return {"status": "desligado", "motivo": "POLLING_ENABLED=false"}
    return await executar_polling()


@api.get("/eventos", dependencies=[Depends(exigir_painel)])
async def listar_eventos():
    docs = await dbmod.db.eventos.find().sort("recebidoEm", -1).limit(50).to_list(50)
    return [Evento.from_mongo(d).to_api() for d in docs]


@api.get("/configuracoes", dependencies=[Depends(exigir_painel)])
async def configuracoes():
    s = settings
    return {
        "horarioComercial": {"ativo": s.horario_comercial_ativo, "inicio": s.horario_comercial_inicio,
                             "fim": s.horario_comercial_fim, "dias": s.horario_comercial_dias, "fuso": s.timezone},
        "janelaMinutos": s.janela_minutos, "limiteAtrasoMinutos": s.limite_atraso_minutos,
        "criticosMaxHoras": s.criticos_max_horas, "maxLeadsDetalhados": s.max_leads_detalhados,
        "leadTtlDias": s.lead_ttl_dias,
        "cron": {"ativo": s.cron_enabled, "expressao": s.cron_expression, "proxima": proxima_varredura()},
        "primeiraEtapa": {"ids": Runtime.ids(), "nomes": Runtime.nomes(), "usarIndiceZero": s.primeira_etapa_usar_indice_zero,
                          "pipelines": Runtime.pipelines()},
        "sync": {"dias": s.sync_dias, "pageSize": s.sync_page_size},
        "polling": {"ativo": s.polling_enabled, "intervaloMin": s.polling_intervalo_min},
        "integracoes": {
            "openai": {"configurada": s.openai_configurada, "modelo": s.openai_model, "timeoutMs": s.openai_timeout_ms},
            "evolution": {"configurada": s.evolution_configurada, "versao": s.evolution_api_version,
                          "instancia": s.evolution_instance or None, "numerosGestor": len(s.gestor_whatsapp)},
            "datacrazy": {"configurada": s.datacrazy_configurado, "url": s.datacrazy_api_url},
        },
    }


def _erro_dc(exc: Exception):
    raise HTTPException(status_code=502, detail=f"API do DataCrazy: {exc}")


@api.get("/assistente/pipelines", dependencies=[Depends(exigir_painel)])
async def assistente_pipelines():
    if not datacrazy.configurado:
        raise HTTPException(status_code=400, detail="Configure o DATACRAZY_API_TOKEN primeiro")
    datacrazy.limpar_cache()
    try:
        saida = []
        for p in await datacrazy.pipelines():
            etapas = await datacrazy.etapas(str(p.get("id")))
            saida.append({"id": str(p.get("id")), "nome": p.get("name"),
                          "etapas": [{"id": str(e.get("id")), "nome": e.get("name"), "index": e.get("index")} for e in etapas]})
        return saida
    except DataCrazyErro as exc:
        _erro_dc(exc)


@api.get("/assistente/atendentes", dependencies=[Depends(exigir_painel)])
async def assistente_atendentes():
    if not datacrazy.configurado:
        raise HTTPException(status_code=400, detail="Configure o DATACRAZY_API_TOKEN primeiro")
    try:
        return [{"id": str(a.get("id")), "userId": a.get("userId"), "nome": a.get("name")} for a in await datacrazy.atendentes()]
    except DataCrazyErro as exc:
        _erro_dc(exc)


class PrimeiraEtapaIn(BaseModel):
    pipelineIds: list[str] = []
    stageIds: list[str] = []
    stageNomes: list[str] = []


@api.get("/assistente/primeira-etapa", dependencies=[Depends(exigir_painel)])
async def ler_primeira_etapa():
    doc = await dbmod.db.configuracoes.find_one({"_id": "primeira_etapa"}) or {}
    return {"pipelineIds": doc.get("pipelineIds", []), "stageIds": doc.get("stageIds", []),
            "stageNomes": doc.get("stageNomes", [])}


@api.post("/assistente/primeira-etapa", dependencies=[Depends(exigir_painel)])
async def salvar_primeira_etapa(body: PrimeiraEtapaIn):
    dados = {"pipelineIds": body.pipelineIds, "stageIds": body.stageIds, "stageNomes": body.stageNomes,
             "atualizadoEm": datetime.now(timezone.utc)}
    await dbmod.db.configuracoes.update_one({"_id": "primeira_etapa"}, {"$set": dados}, upsert=True)
    aplicar_runtime(dados)
    return {"ok": True, "efetivo": {"ids": Runtime.ids(), "nomes": Runtime.nomes(), "pipelines": Runtime.pipelines()}}


def aplicar_runtime(doc: dict) -> None:
    Runtime.extra_ids = [str(i) for i in doc.get("stageIds", [])]
    Runtime.extra_nomes = list(doc.get("stageNomes", []))
    Runtime.pipeline_ids = [str(i) for i in doc.get("pipelineIds", [])]


async def carregar_runtime() -> None:
    await ajustes_svc.carregar()
    doc = await dbmod.db.configuracoes.find_one({"_id": "primeira_etapa"})
    if doc:
        aplicar_runtime(doc)


@api.post("/sync")
async def sync(async_: bool = Query(True, alias="async"), _=Depends(exigir_api_ou_painel)):
    if not datacrazy.configurado:
        raise HTTPException(status_code=400, detail="Configure o DATACRAZY_API_TOKEN primeiro")
    estado = await dbmod.db.configuracoes.find_one({"_id": "sync"}) or {}
    if estado.get("rodando"):
        raise HTTPException(status_code=409, detail="Sync já em andamento")
    if async_:
        _em_segundo_plano(executar_sync())
        return JSONResponse(status_code=202, content={"status": "aceito"})
    return await executar_sync()


@api.get("/sync/status", dependencies=[Depends(exigir_painel)])
async def sync_status():
    doc = await dbmod.db.configuracoes.find_one({"_id": "sync"}) or {}
    doc.pop("_id", None)
    return doc


@api.get("/polling/status", dependencies=[Depends(exigir_painel)])
async def polling_status():
    return await _status_polling()


@api.get("/guia", dependencies=[Depends(exigir_painel)])
async def guia(request: Request):
    proto = request.headers.get("x-forwarded-proto", request.url.scheme).split(",")[0]
    host = request.headers.get("x-forwarded-host") or request.headers.get("host", "")
    base = f"{proto}://{host.split(',')[0].strip()}"
    texto = GUIA_PATH.read_text(encoding="utf-8").replace("{{APP_URL}}", base)
    ensino = GUIA_ENSINO_PATH.read_text(encoding="utf-8").replace("{{APP_URL}}", base)
    return {"markdown": texto, "ensino": ensino, "appUrl": base}


@api.get("/ajustes", dependencies=[Depends(exigir_painel)])
async def ler_ajustes():
    return {"valores": ajustes_svc.atuais().model_dump(), "intervalos": list(ajustes_svc.INTERVALOS)}


@api.put("/ajustes", dependencies=[Depends(exigir_painel)])
async def salvar_ajustes(body: ajustes_svc.Ajustes):
    ttl_mudou = await ajustes_svc.salvar(body)
    if ttl_mudou:
        await dbmod.ensure_indexes()
    reagendar()
    _estado["runtime_em"] = time.monotonic()
    return {"ok": True, "valores": ajustes_svc.atuais().model_dump(), "proximaVarredura": proxima_varredura()}
