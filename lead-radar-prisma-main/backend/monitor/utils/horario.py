from datetime import datetime
from zoneinfo import ZoneInfo


def _hm(s: str) -> tuple[int, int]:
    h, m = s.split(":")
    return int(h), int(m)


def dentro_horario_comercial(agora: datetime, ativo: bool, inicio: str, fim: str, dias: list[int], tz: str) -> bool:
    if not ativo:
        return True
    local = agora.astimezone(ZoneInfo(tz))
    dia_semana = (local.weekday() + 1) % 7  # 0=domingo ... 6=sábado
    if dia_semana not in dias:
        return False
    atual = (local.hour, local.minute)
    return _hm(inicio) <= atual <= _hm(fim)
