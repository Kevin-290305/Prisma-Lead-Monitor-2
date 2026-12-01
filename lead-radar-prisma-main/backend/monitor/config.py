import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent.parent / ".env")


def _list(name: str, default: str = "") -> list[str]:
    return [p.strip() for p in os.environ.get(name, default).split(",") if p.strip()]


def _bool(name: str, default: bool) -> bool:
    v = os.environ.get(name)
    if v is None or v == "":
        return default
    return v.strip().lower() in ("1", "true", "yes", "sim", "on")


def _int(name: str, default: int) -> int:
    v = os.environ.get(name, "").strip()
    return int(v) if v else default


@dataclass
class Settings:
    mongo_url: str = ""
    db_name: str = ""
    lead_ttl_dias: int = 30
    webhook_secret: str = ""
    api_bearer_token: str = ""
    cron_secret: str = ""
    painel_usuario: str = ""
    painel_senha: str = ""
    jwt_secret: str = ""
    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"
    openai_timeout_ms: int = 20000
    evolution_api_url: str = ""
    evolution_api_key: str = ""
    evolution_instance: str = ""
    evolution_api_version: str = "2"
    gestor_whatsapp: list[str] = field(default_factory=list)
    datacrazy_api_url: str = "https://api.g1.datacrazy.io"
    datacrazy_api_token: str = ""
    datacrazy_pipeline_ids: list[str] = field(default_factory=list)
    sync_dias: int = 30
    sync_page_size: int = 100
    primeira_etapa_nomes: list[str] = field(default_factory=lambda: ["Novo Lead"])
    primeira_etapa_ids: list[str] = field(default_factory=list)
    primeira_etapa_usar_indice_zero: bool = False
    cron_enabled: bool = True
    cron_expression: str = "0,30 * * * *"
    janela_minutos: int = 30
    limite_atraso_minutos: int = 30
    criticos_max_horas: int = 0
    max_leads_detalhados: int = 30
    horario_comercial_ativo: bool = True
    horario_comercial_inicio: str = "08:00"
    horario_comercial_fim: str = "19:00"
    horario_comercial_dias: list[int] = field(default_factory=lambda: [1, 2, 3, 4, 5])
    timezone: str = "America/Sao_Paulo"
    polling_enabled: bool = False
    polling_intervalo_min: int = 2
    nome_empresa: str = "Prisma"

    @classmethod
    def from_env(cls) -> "Settings":
        return cls(
            mongo_url=os.environ.get("MONGODB_URI") or os.environ.get("MONGO_URL", ""),
            db_name=os.environ.get("DB_NAME", ""),
            lead_ttl_dias=_int("LEAD_TTL_DIAS", 30),
            webhook_secret=os.environ.get("WEBHOOK_SECRET", ""),
            api_bearer_token=os.environ.get("API_BEARER_TOKEN", ""),
            cron_secret=os.environ.get("CRON_SECRET", ""),
            painel_usuario=os.environ.get("PAINEL_USUARIO", ""),
            painel_senha=os.environ.get("PAINEL_SENHA", ""),
            jwt_secret=os.environ.get("JWT_SECRET", ""),
            openai_api_key=os.environ.get("OPENAI_API_KEY", ""),
            openai_model=os.environ.get("OPENAI_MODEL") or "gpt-4o-mini",
            openai_timeout_ms=_int("OPENAI_TIMEOUT_MS", 20000),
            evolution_api_url=os.environ.get("EVOLUTION_API_URL", "").rstrip("/"),
            evolution_api_key=os.environ.get("EVOLUTION_API_KEY", ""),
            evolution_instance=os.environ.get("EVOLUTION_INSTANCE", ""),
            evolution_api_version=os.environ.get("EVOLUTION_API_VERSION") or "2",
            gestor_whatsapp=_list("GESTOR_WHATSAPP"),
            datacrazy_api_url=(os.environ.get("DATACRAZY_API_URL") or "https://api.g1.datacrazy.io").rstrip("/"),
            datacrazy_api_token=os.environ.get("DATACRAZY_API_TOKEN", ""),
            datacrazy_pipeline_ids=_list("DATACRAZY_PIPELINE_IDS"),
            sync_dias=_int("SYNC_DIAS", 30),
            sync_page_size=_int("SYNC_PAGE_SIZE", 100),
            primeira_etapa_nomes=_list("PRIMEIRA_ETAPA_NOMES", "Novo Lead"),
            primeira_etapa_ids=_list("PRIMEIRA_ETAPA_IDS"),
            primeira_etapa_usar_indice_zero=_bool("PRIMEIRA_ETAPA_USAR_INDICE_ZERO", False),
            cron_enabled=_bool("CRON_ENABLED", True) and not os.environ.get("VERCEL"),
            cron_expression=os.environ.get("CRON_EXPRESSION") or "0,30 * * * *",
            janela_minutos=_int("JANELA_MINUTOS", 30),
            limite_atraso_minutos=_int("LIMITE_ATRASO_MINUTOS", 30),
            criticos_max_horas=_int("CRITICOS_MAX_HORAS", 0),
            max_leads_detalhados=_int("MAX_LEADS_DETALHADOS", 30),
            horario_comercial_ativo=_bool("HORARIO_COMERCIAL_ATIVO", True),
            horario_comercial_inicio=os.environ.get("HORARIO_COMERCIAL_INICIO") or "08:00",
            horario_comercial_fim=os.environ.get("HORARIO_COMERCIAL_FIM") or "19:00",
            horario_comercial_dias=[int(d) for d in _list("HORARIO_COMERCIAL_DIAS", "1,2,3,4,5")],
            timezone=os.environ.get("TIMEZONE") or "America/Sao_Paulo",
            polling_enabled=_bool("POLLING_ENABLED", False),
            polling_intervalo_min=_int("POLLING_INTERVALO_MIN", 2),
            nome_empresa=os.environ.get("NOME_EMPRESA") or "Prisma",
        )

    @property
    def openai_configurada(self) -> bool:
        return bool(self.openai_api_key)

    @property
    def evolution_configurada(self) -> bool:
        return bool(self.evolution_api_url and self.evolution_api_key and self.evolution_instance and self.gestor_whatsapp)

    @property
    def datacrazy_configurado(self) -> bool:
        return bool(self.datacrazy_api_token)


REQUIRED = {
    "MONGO_URL/MONGODB_URI": "mongo_url",
    "DB_NAME": "db_name",
    "WEBHOOK_SECRET": "webhook_secret",
    "API_BEARER_TOKEN": "api_bearer_token",
    "PAINEL_USUARIO": "painel_usuario",
    "PAINEL_SENHA": "painel_senha",
    "JWT_SECRET": "jwt_secret",
}


def validate_required(s: Settings) -> None:
    missing = [name for name, attr in REQUIRED.items() if not getattr(s, attr)]
    if missing:
        raise RuntimeError(
            "Variáveis de ambiente obrigatórias ausentes: " + ", ".join(missing)
            + ". Consulte backend/.env.example."
        )


settings = Settings.from_env()


class Runtime:
    """Primeira etapa/pipelines gravadas pelo Assistente de configuração (somadas às do .env)."""

    extra_ids: list[str] = []
    extra_nomes: list[str] = []
    pipeline_ids: list[str] = []

    @classmethod
    def ids(cls) -> list[str]:
        return list(dict.fromkeys(settings.primeira_etapa_ids + cls.extra_ids))

    @classmethod
    def nomes(cls) -> list[str]:
        return list(dict.fromkeys(settings.primeira_etapa_nomes + cls.extra_nomes))

    @classmethod
    def pipelines(cls) -> list[str]:
        return list(dict.fromkeys(settings.datacrazy_pipeline_ids + cls.pipeline_ids))
