import re
from datetime import datetime, timezone
from typing import Any, Optional


def _get(obj: Any, path: str) -> Any:
    cur = obj
    for part in path.split("."):
        if not isinstance(cur, dict) or part not in cur:
            return None
        cur = cur[part]
    return cur


def _first(fontes: list[dict], paths: list[str], scalar: bool = True) -> Any:
    for fonte in fontes:
        for p in paths:
            v = _get(fonte, p)
            if v is None or v == "":
                continue
            if scalar and isinstance(v, (dict, list)):
                continue
            return v
    return None


def _str(v: Any) -> Optional[str]:
    return None if v is None else str(v).strip() or None


def _valor(v: Any) -> Optional[float]:
    if v in (None, "") or isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return float(v)
    s = str(v).strip().replace("R$", "").replace(" ", "")
    if "," in s and "." in s and s.rfind(".") > s.rfind(","):
        s = s.replace(",", "")
    elif "," in s:
        s = s.replace(".", "").replace(",", ".")
    elif re.fullmatch(r"\d{1,3}(\.\d{3})+", s):
        s = s.replace(".", "")
    try:
        return float(s)
    except ValueError:
        return None


def parse_data(v: Any) -> Optional[datetime]:
    if v in (None, ""):
        return None
    try:
        if isinstance(v, (int, float)):
            ts = v / 1000 if v > 1e11 else v
            return datetime.fromtimestamp(ts, tz=timezone.utc)
        d = datetime.fromisoformat(str(v).strip().replace("Z", "+00:00"))
        return d if d.tzinfo else d.replace(tzinfo=timezone.utc)
    except (ValueError, OverflowError, OSError):
        return None


def _tipo_evento(raw: str) -> str:
    t = (raw or "").lower()
    if any(k in t for k in ("delet", "remov", "exclu", "apag")):
        return "exclusao"
    if any(k in t for k in ("move", "stage", "etapa")):
        return "movimentacao"
    if any(k in t for k in ("creat", "cria", "novo", "new", "add")):
        return "criacao"
    return "atualizacao"


def normalizar_evento(payload: dict) -> dict:
    """Extrai os campos do evento do DataCrazy procurando em vários caminhos (raiz, data.*, data.data.*)."""
    fontes = [payload]
    for chave in ("data", "payload", "body"):
        sub = payload.get(chave) if isinstance(payload, dict) else None
        if isinstance(sub, dict):
            fontes.append(sub)
            if isinstance(sub.get("data"), dict):
                fontes.append(sub["data"])

    evento_raw = _str(_first(fontes, ["event", "evento", "type", "tipo", "action", "trigger", "eventType"])) or ""
    business_id = _str(_first(fontes, ["businessId", "business.id", "negocio.id", "dealId", "deal.id"]))
    lead_id = _str(_first(fontes, ["leadId", "lead.id", "business.leadId", "contactId", "contact.id"]))
    parece_negocio = any(_first(fontes, [p]) is not None for p in ("stageId", "pipelineId", "lastMovedAt")) and lead_id
    id_raiz = _str(_first(fontes, ["id"]))

    if business_id:
        datacrazy_id = business_id
    elif id_raiz:
        datacrazy_id = id_raiz
        if not parece_negocio and not lead_id:
            lead_id = id_raiz
    else:
        datacrazy_id = lead_id

    stage_obj = _first(fontes, ["stage", "business.stage", "etapa"], scalar=False)
    stage_name = _str(_first(fontes, ["stage.name", "business.stage.name", "stageName", "etapa.name", "etapa.nome"]))
    if not stage_name and isinstance(stage_obj, str):
        stage_name = _str(stage_obj)
    stage_id = _str(_first(fontes, ["stage.id", "business.stage.id", "stageId", "business.stageId", "etapa.id"]))
    stage_index = _first(fontes, ["stage.index", "business.stage.index", "stageIndex"])
    pipeline_id = _str(_first(fontes, ["pipelineId", "stage.pipelineId", "pipeline.id", "business.pipelineId"]))

    return {
        "evento": _tipo_evento(evento_raw),
        "eventoOriginal": evento_raw or None,
        "datacrazyId": datacrazy_id,
        "datacrazyLeadId": lead_id,
        "nome": _str(_first(fontes, ["lead.name", "name", "contact.name", "business.lead.name", "leadName", "nome"])),
        "telefone": _str(_first(fontes, ["lead.rawPhone", "lead.phone", "rawPhone", "phone", "whatsapp",
                                         "contact.phone", "telefone"])),
        "etapaNome": stage_name,
        "etapaId": stage_id,
        "etapaIndex": stage_index,
        "pipelineId": pipeline_id,
        "vendedorNome": _str(_first(fontes, ["attendant.name", "owner.name", "responsible.name", "attendantName",
                                             "business.attendant.name", "vendedor"])),
        "vendedorId": _str(_first(fontes, ["attendantId", "attendant.id", "owner.id", "responsible.id",
                                           "business.attendantId"])),
        "status": (_str(_first(fontes, ["status", "business.status", "statusNegocio"])) or "").lower() or None,
        "valor": _valor(_first(fontes, ["total", "business.total", "value", "valor", "amount", "business.value"])),
        "createdAt": parse_data(_first(fontes, ["createdAt", "business.createdAt", "created_at"])),
        "lastMovedAt": parse_data(_first(fontes, ["lastMovedAt", "business.lastMovedAt"])),
    }
