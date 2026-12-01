import hmac
import time
from collections import defaultdict
from datetime import datetime, timedelta, timezone

import jwt
from fastapi import HTTPException, Request

from monitor.config import settings

_tentativas: dict[str, list[float]] = defaultdict(list)
MAX_TENTATIVAS, JANELA_S = 5, 900


def igual(a: str, b: str) -> bool:
    return bool(a) and bool(b) and hmac.compare_digest(a.encode(), b.encode())


def _bearer(request: Request) -> str:
    auth = request.headers.get("authorization", "")
    return auth[7:].strip() if auth.lower().startswith("bearer ") else ""


def verificar_segredo_webhook(request: Request) -> None:
    candidatos = [request.headers.get("x-webhook-secret", ""), _bearer(request), request.query_params.get("secret", "")]
    if not any(igual(c, settings.webhook_secret) for c in candidatos):
        raise HTTPException(status_code=401, detail="segredo inválido")


def _ip(request: Request) -> str:
    fwd = request.headers.get("x-forwarded-for", "")
    return fwd.split(",")[0].strip() if fwd else (request.client.host if request.client else "?")


def login(request: Request, usuario: str, senha: str) -> str:
    ip, agora = _ip(request), time.monotonic()
    _tentativas[ip] = [t for t in _tentativas[ip] if agora - t < JANELA_S]
    if len(_tentativas[ip]) >= MAX_TENTATIVAS:
        raise HTTPException(status_code=429, detail="Muitas tentativas. Aguarde 15 minutos.")
    if not (igual(usuario.strip().lower(), settings.painel_usuario.lower()) and igual(senha, settings.painel_senha)):
        _tentativas[ip].append(agora)
        raise HTTPException(status_code=401, detail="Usuário ou senha inválidos")
    _tentativas.pop(ip, None)
    exp = datetime.now(timezone.utc) + timedelta(hours=12)
    return jwt.encode({"sub": settings.painel_usuario, "exp": exp}, settings.jwt_secret, algorithm="HS256")


def _jwt_valido(token: str) -> bool:
    try:
        jwt.decode(token, settings.jwt_secret, algorithms=["HS256"])
        return True
    except jwt.PyJWTError:
        return False


def exigir_painel(request: Request) -> None:
    if not _jwt_valido(_bearer(request)):
        raise HTTPException(status_code=401, detail="Faça login novamente")


def exigir_api_ou_painel(request: Request) -> str:
    token = _bearer(request)
    if igual(token, settings.api_bearer_token):
        return "api"
    if _jwt_valido(token):
        return "painel"
    raise HTTPException(status_code=401, detail="Bearer token inválido")
