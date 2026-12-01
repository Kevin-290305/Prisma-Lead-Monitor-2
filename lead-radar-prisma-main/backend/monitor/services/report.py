from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from monitor import db as dbmod
from monitor.config import settings
from monitor.models import Lead
from monitor.utils.text import formatar_duracao

TOP_LEADS = 5


async def _agrupar(filtro: dict, agora: datetime) -> list[dict]:
    pipeline = [
        {"$match": filtro},
        {"$group": {"_id": "$vendedorResponsavel", "total": {"$sum": 1}, "maisAntigo": {"$min": "$entrouEm"}}},
        {"$sort": {"total": -1, "maisAntigo": 1}},
    ]
    out = []
    async for g in dbmod.db.leads.aggregate(pipeline):
        minutos = (agora - g["maisAntigo"]).total_seconds() / 60 if g["maisAntigo"] else 0
        out.append({"vendedor": g["_id"] or "Sem vendedor", "total": g["total"],
                    "maisAntigoMin": int(minutos), "maisAntigoFmt": formatar_duracao(minutos)})
    return out


async def _bloco(filtro: dict, agora: datetime, limite: int) -> dict:
    total = await dbmod.db.leads.count_documents(filtro)
    docs = await dbmod.db.leads.find(filtro).sort("entrouEm", 1).limit(limite).to_list(limite)
    leads = []
    for d in docs:
        lead = Lead.from_mongo(d)
        minutos = (agora - lead.entrouEm).total_seconds() / 60
        leads.append({"id": lead.datacrazyId, "nome": lead.nome or "(sem nome)", "telefone": lead.telefone or "-",
                      "vendedor": lead.vendedorResponsavel, "etapa": lead.etapaAtual,
                      "minutosParado": int(minutos), "tempoFmt": formatar_duracao(minutos),
                      "entrouEm": lead.entrouEm.isoformat()})
    return {"total": total, "omitidos": max(0, total - len(leads)), "porVendedor": await _agrupar(filtro, agora),
            "leads": leads}


def filtros(agora: datetime) -> dict[str, dict]:
    criticos = {"isPrimeiraEtapa": True, "entrouEm": {"$lte": agora - timedelta(minutes=settings.limite_atraso_minutos)}}
    if settings.criticos_max_horas > 0:
        criticos["entrouEm"]["$gte"] = agora - timedelta(hours=settings.criticos_max_horas)
    janela = agora - timedelta(minutes=settings.janela_minutos)
    return {
        "criticos": criticos,
        "novos": {"entrouEm": {"$gte": janela}},
        "avancos": {"isPrimeiraEtapa": False, "saiuPrimeiraEtapaEm": {"$gte": janela}, "statusNegocio": {"$ne": "lost"}},
    }


async def coletar_dados(agora: datetime | None = None, limite: int | None = None) -> dict:
    agora = agora or datetime.now(timezone.utc)
    f = filtros(agora)
    lim = limite or settings.max_leads_detalhados
    local = agora.astimezone(ZoneInfo(settings.timezone))
    return {
        "geradoEm": local.strftime("%d/%m/%Y %H:%M"),
        "empresa": settings.nome_empresa,
        "janelaMinutos": settings.janela_minutos,
        "limiteAtrasoMinutos": settings.limite_atraso_minutos,
        "criticos": await _bloco(f["criticos"], agora, lim),
        "novos": await _bloco(f["novos"], agora, lim),
        "avancos": {"total": await dbmod.db.leads.count_documents(f["avancos"])},
    }


def mensagem_padrao(dados: dict) -> str:
    linhas = [f"✅ *{dados.get('empresa', 'Prisma')} · Lead Monitor — {dados['geradoEm']}*",
              f"Nenhum lead crítico e nenhum lead novo nos últimos {dados['janelaMinutos']} min."]
    if dados["avancos"]["total"]:
        linhas.append(f"✅ Avanços no funil: {dados['avancos']['total']}")
    return "\n".join(linhas)


def relatorio_template(dados: dict) -> str:
    c, nv, av = dados["criticos"], dados["novos"], dados["avancos"]
    linhas = [f"📊 *Relatório de Leads · {dados.get('empresa', 'Prisma')} — {dados['geradoEm']}*", ""]
    linhas.append(f"🚨 *Leads críticos: {c['total']}* (parados há {dados['limiteAtrasoMinutos']} min ou mais)")
    if c["total"]:
        for g in c["porVendedor"][:8]:
            linhas.append(f"• {g['vendedor']}: {g['total']} (mais antigo {g['maisAntigoFmt']})")
        if len(c["porVendedor"]) > 8:
            linhas.append(f"• +{len(c['porVendedor']) - 8} vendedores")
        for lead in c["leads"][:TOP_LEADS]:
            linhas.append(f"  - {lead['nome']} | {lead['telefone']} | {lead['tempoFmt']} | {lead['vendedor']}")
        resto = c["total"] - min(TOP_LEADS, len(c["leads"]))
        if resto > 0:
            linhas.append(f"  +{resto} leads não listados")
    linhas += ["", f"🆕 *Novos leads ({dados['janelaMinutos']} min): {nv['total']}*"]
    for g in nv["porVendedor"][:8]:
        linhas.append(f"• {g['vendedor']}: {g['total']}")
    linhas += ["", f"✅ *Avanços no funil: {av['total']}*", ""]
    if c["total"]:
        pior = c["porVendedor"][0]
        linhas.append(f"🎯 *Gargalo:* {pior['vendedor']} concentra {pior['total']} lead(s) parado(s). "
                      f"Priorize o primeiro contato agora, começando pelos mais antigos.")
    else:
        linhas.append("🎯 *Gargalo:* nenhum lead parado. Mantenha o ritmo de atendimento dos novos leads.")
    return "\n".join(linhas)
