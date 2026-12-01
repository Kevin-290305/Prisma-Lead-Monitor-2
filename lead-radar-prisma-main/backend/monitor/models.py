from datetime import datetime
from typing import Annotated, Any, Optional

from bson import ObjectId
from pydantic import BaseModel, BeforeValidator, ConfigDict, Field

PyObjectId = Annotated[str, BeforeValidator(lambda v: str(v) if isinstance(v, ObjectId) else v)]


class BaseDocument(BaseModel):
    model_config = ConfigDict(populate_by_name=True, extra="ignore")
    id: Optional[PyObjectId] = Field(default=None, alias="_id")

    @classmethod
    def from_mongo(cls, doc: dict | None):
        return cls.model_validate(doc) if doc else None

    def to_mongo(self) -> dict:
        data = self.model_dump(by_alias=True, exclude_none=False)
        if data.get("_id") is None:
            data.pop("_id", None)
        return data

    def to_api(self) -> dict:
        return self.model_dump(mode="json")


class Lead(BaseDocument):
    datacrazyId: str
    datacrazyLeadId: Optional[str] = None
    nome: Optional[str] = None
    telefone: Optional[str] = None
    etapaAtual: Optional[str] = None
    etapaAtualId: Optional[str] = None
    etapaAnterior: Optional[str] = None
    isPrimeiraEtapa: bool = False
    statusNegocio: Optional[str] = None
    vendedorResponsavel: str = "Sem vendedor"
    vendedorId: Optional[str] = None
    entrouEm: datetime
    ultimaMovimentacaoEm: datetime
    saiuPrimeiraEtapaEm: Optional[datetime] = None
    valor: Optional[float] = None
    ganhoEm: Optional[datetime] = None
    origem: Optional[str] = None


class Varredura(BaseDocument):
    iniciadaEm: datetime
    gatilho: str
    force: bool = False
    status: str
    motivo: Optional[str] = None
    totais: dict[str, int] = Field(default_factory=dict)
    origemTexto: Optional[str] = None
    statusEnvio: Optional[str] = None
    envioDetalhes: list[dict[str, Any]] = Field(default_factory=list)
    mensagem: Optional[str] = None
    erroIA: Optional[str] = None
    duracaoMs: int = 0


class Evento(BaseDocument):
    recebidoEm: datetime
    payload: Any
    resultado: str
    motivo: Optional[str] = None
    datacrazyId: Optional[str] = None
