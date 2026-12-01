import re
from typing import Literal

from pydantic import BaseModel, Field, field_validator, model_validator

from monitor import db as dbmod
from monitor.config import settings

INTERVALOS = {15: "*/15 * * * *", 30: "0,30 * * * *", 60: "0 * * * *", 120: "0 */2 * * *"}
DOC_ID = "ajustes"


def intervalo_atual() -> int:
    for minutos, expr in INTERVALOS.items():
        if expr == settings.cron_expression:
            return minutos
    return 30


class Ajustes(BaseModel):
    nomeEmpresa: str = Field(min_length=1, max_length=60)
    cronAtivo: bool
    intervaloVarreduraMin: Literal[15, 30, 60, 120]
    janelaMinutos: int = Field(ge=5, le=240)
    limiteAtrasoMinutos: int = Field(ge=5, le=1440)
    criticosMaxHoras: int = Field(ge=0, le=720)
    maxLeadsDetalhados: int = Field(ge=5, le=100)
    horarioAtivo: bool
    horarioInicio: str
    horarioFim: str
    horarioDias: list[int]
    gestorWhatsapp: list[str]
    primeiraEtapaNomes: list[str]
    usarIndiceZero: bool
    pollingAtivo: bool
    pollingIntervaloMin: int = Field(ge=1, le=60)
    syncDias: int = Field(ge=1, le=365)
    leadTtlDias: int = Field(ge=7, le=365)

    @field_validator("nomeEmpresa")
    @classmethod
    def _empresa(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("informe o nome da empresa")
        return v.strip()

    @field_validator("horarioInicio", "horarioFim")
    @classmethod
    def _hora(cls, v: str) -> str:
        if not re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", v):
            raise ValueError("use o formato HH:MM")
        return v

    @field_validator("horarioDias")
    @classmethod
    def _dias(cls, v: list[int]) -> list[int]:
        if not v or any(d < 0 or d > 6 for d in v):
            raise ValueError("escolha pelo menos um dia (0=domingo ... 6=sábado)")
        return sorted(set(v))

    @field_validator("gestorWhatsapp")
    @classmethod
    def _numeros(cls, v: list[str]) -> list[str]:
        limpos = [re.sub(r"\D", "", n) for n in v if n.strip()]
        if any(len(n) < 10 or len(n) > 13 for n in limpos):
            raise ValueError("cada número deve ter DDD + número (10 a 13 dígitos)")
        return limpos

    @field_validator("primeiraEtapaNomes")
    @classmethod
    def _nomes(cls, v: list[str]) -> list[str]:
        return [n.strip() for n in v if n.strip()]

    @model_validator(mode="after")
    def _intervalo_horas(self):
        if self.horarioInicio >= self.horarioFim:
            raise ValueError("o início do expediente deve ser antes do término")
        if not self.primeiraEtapaNomes and not self.usarIndiceZero:
            raise ValueError("informe ao menos um nome de primeira etapa ou ative 'Usar a 1ª posição do funil'")
        return self


def atuais() -> Ajustes:
    s = settings
    return Ajustes.model_construct(
        nomeEmpresa=s.nome_empresa, cronAtivo=s.cron_enabled, intervaloVarreduraMin=intervalo_atual(),
        janelaMinutos=s.janela_minutos, limiteAtrasoMinutos=s.limite_atraso_minutos,
        criticosMaxHoras=s.criticos_max_horas, maxLeadsDetalhados=s.max_leads_detalhados,
        horarioAtivo=s.horario_comercial_ativo, horarioInicio=s.horario_comercial_inicio,
        horarioFim=s.horario_comercial_fim, horarioDias=s.horario_comercial_dias,
        gestorWhatsapp=s.gestor_whatsapp, primeiraEtapaNomes=s.primeira_etapa_nomes,
        usarIndiceZero=s.primeira_etapa_usar_indice_zero, pollingAtivo=s.polling_enabled,
        pollingIntervaloMin=s.polling_intervalo_min, syncDias=s.sync_dias, leadTtlDias=s.lead_ttl_dias,
    )


def aplicar(a: dict) -> None:
    s = settings
    s.nome_empresa = a["nomeEmpresa"]
    s.cron_enabled = a["cronAtivo"]
    s.cron_expression = INTERVALOS[int(a["intervaloVarreduraMin"])]
    s.janela_minutos = a["janelaMinutos"]
    s.limite_atraso_minutos = a["limiteAtrasoMinutos"]
    s.criticos_max_horas = a["criticosMaxHoras"]
    s.max_leads_detalhados = a["maxLeadsDetalhados"]
    s.horario_comercial_ativo = a["horarioAtivo"]
    s.horario_comercial_inicio = a["horarioInicio"]
    s.horario_comercial_fim = a["horarioFim"]
    s.horario_comercial_dias = a["horarioDias"]
    s.gestor_whatsapp = a["gestorWhatsapp"]
    s.primeira_etapa_nomes = a["primeiraEtapaNomes"]
    s.primeira_etapa_usar_indice_zero = a["usarIndiceZero"]
    s.polling_enabled = a["pollingAtivo"]
    s.polling_intervalo_min = a["pollingIntervaloMin"]
    s.sync_dias = a["syncDias"]
    s.lead_ttl_dias = a["leadTtlDias"]


async def carregar() -> None:
    doc = await dbmod.db.configuracoes.find_one({"_id": DOC_ID})
    if doc:
        doc.pop("_id", None)
        try:
            aplicar(Ajustes(**doc).model_dump())
        except ValueError:
            pass


async def salvar(a: Ajustes) -> bool:
    """Grava e aplica. Retorna True se o TTL mudou (índice precisa ser atualizado)."""
    ttl_mudou = a.leadTtlDias != settings.lead_ttl_dias
    dados = a.model_dump()
    await dbmod.db.configuracoes.update_one({"_id": DOC_ID}, {"$set": dados}, upsert=True)
    aplicar(dados)
    return ttl_mudou
