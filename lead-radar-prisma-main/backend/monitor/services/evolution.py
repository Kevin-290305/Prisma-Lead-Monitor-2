import asyncio

import httpx

from monitor.config import settings
from monitor.utils.logjson import log
from monitor.utils.text import dividir_mensagem, normalizar_numero

BACKOFFS = [1, 4]


def _corpo(numero: str, texto: str) -> dict:
    if str(settings.evolution_api_version).startswith("1"):
        return {"number": numero, "textMessage": {"text": texto}}
    return {"number": numero, "text": texto}


async def _enviar_parte(http: httpx.AsyncClient, numero: str, texto: str) -> None:
    url = f"{settings.evolution_api_url}/message/sendText/{settings.evolution_instance}"
    erro = ""
    for tentativa in range(3):
        try:
            r = await http.post(url, json=_corpo(numero, texto), headers={"apikey": settings.evolution_api_key})
            if r.status_code < 400:
                return
            if r.status_code != 429 and r.status_code < 500:
                raise RuntimeError(f"HTTP {r.status_code}: {r.text[:200]}")
            erro = f"HTTP {r.status_code}"
        except httpx.HTTPError as exc:
            erro = f"rede: {exc.__class__.__name__}"
        log("warning", "evolution_retry", tentativa=tentativa + 1, erro=erro)
        if tentativa < 2:
            await asyncio.sleep(BACKOFFS[tentativa])
    raise RuntimeError(f"falhou após 3 tentativas ({erro})")


async def enviar_whatsapp(texto: str) -> tuple[str, list[dict]]:
    """Retorna (statusEnvio, detalhes). statusEnvio: enviado | parcial | falhou | nao_configurado."""
    if not settings.evolution_configurada:
        return "nao_configurado", [{"erro": "Evolution API ou GESTOR_WHATSAPP não configurados"}]
    partes = dividir_mensagem(texto, 3500)
    detalhes = []
    async with httpx.AsyncClient(timeout=20) as http:
        for bruto in settings.gestor_whatsapp:
            numero = normalizar_numero(bruto)
            try:
                for parte in partes:
                    await _enviar_parte(http, numero, parte)
                detalhes.append({"numero": numero[:4] + "****" + numero[-2:], "ok": True, "partes": len(partes)})
            except Exception as exc:
                detalhes.append({"numero": numero[:4] + "****" + numero[-2:], "ok": False, "erro": str(exc)[:200]})
    oks = sum(1 for d in detalhes if d["ok"])
    if oks == 0:
        return "falhou", detalhes
    return ("enviado" if oks == len(detalhes) else "parcial"), detalhes
