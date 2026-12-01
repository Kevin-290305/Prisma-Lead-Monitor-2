import asyncio
import time
from typing import Any, Optional

import httpx

from monitor.config import settings
from monitor.utils.logjson import log

CACHE_TTL = 600
SKIP_MAXIMO = 10000


class DataCrazyErro(Exception):
    pass


def _lista(resp: Any) -> list:
    if isinstance(resp, list):
        return resp
    if isinstance(resp, dict) and isinstance(resp.get("data"), list):
        return resp["data"]
    return []


class DataCrazyClient:
    def __init__(self) -> None:
        self._cache: dict[str, tuple[float, Any]] = {}
        self._http: Optional[httpx.AsyncClient] = None

    @property
    def configurado(self) -> bool:
        return settings.datacrazy_configurado

    def _cliente(self) -> httpx.AsyncClient:
        if self._http is None:
            self._http = httpx.AsyncClient(base_url=settings.datacrazy_api_url, timeout=20)
        return self._http

    async def fechar(self) -> None:
        if self._http is not None:
            await self._http.aclose()
            self._http = None

    def limpar_cache(self) -> None:
        self._cache.clear()

    async def _get(self, path: str, params: Optional[dict] = None, tentativas: int = 4) -> Any:
        if not self.configurado:
            raise DataCrazyErro("DATACRAZY_API_TOKEN não configurado")
        headers = {"Authorization": f"Bearer {settings.datacrazy_api_token}", "Accept": "application/json"}
        ultimo_erro = ""
        for tentativa in range(tentativas):
            espera = 2 ** tentativa
            try:
                r = await self._cliente().get(path, params=params, headers=headers)
                if r.status_code == 429 or r.status_code >= 500:
                    ultimo_erro = f"HTTP {r.status_code}"
                    ra = r.headers.get("retry-after")
                    if ra and ra.isdigit():
                        espera = min(int(ra), 30)
                    log("warning", "datacrazy_retry", path=path, status=r.status_code, tentativa=tentativa + 1)
                elif r.status_code >= 400:
                    raise DataCrazyErro(f"HTTP {r.status_code} em {path}: {r.text[:200]}")
                else:
                    return r.json()
            except httpx.HTTPError as exc:
                ultimo_erro = f"rede: {exc.__class__.__name__}"
                log("warning", "datacrazy_retry", path=path, erro=ultimo_erro, tentativa=tentativa + 1)
            if tentativa < tentativas - 1:
                await asyncio.sleep(espera)
        raise DataCrazyErro(f"Falha após {tentativas} tentativas em {path}: {ultimo_erro}")

    async def _cached(self, chave: str, loader):
        hit = self._cache.get(chave)
        if hit and hit[0] > time.monotonic():
            return hit[1]
        valor = await loader()
        self._cache[chave] = (time.monotonic() + CACHE_TTL, valor)
        return valor

    async def pipelines(self) -> list[dict]:
        return await self._cached("pipelines", lambda: self._pipelines_raw())

    async def _pipelines_raw(self) -> list[dict]:
        return _lista(await self._get("/api/v1/pipelines"))

    async def etapas(self, pipeline_id: str) -> list[dict]:
        async def load():
            dados = _lista(await self._get(f"/api/v1/pipelines/{pipeline_id}/stages"))
            return sorted(dados, key=lambda s: s.get("index") if isinstance(s.get("index"), int) else 999)
        return await self._cached(f"stages:{pipeline_id}", load)

    async def mapa_etapas(self) -> dict[str, dict]:
        """{stage_id: {name, index, pipelineId, pipelineName}} de todas as pipelines."""
        async def load():
            mapa = {}
            for p in await self.pipelines():
                pid = str(p.get("id"))
                for s in await self.etapas(pid):
                    mapa[str(s.get("id"))] = {"name": s.get("name"), "index": s.get("index"),
                                              "pipelineId": pid, "pipelineName": p.get("name")}
            return mapa
        return await self._cached("mapa_etapas", load)

    async def atendentes(self) -> list[dict]:
        return await self._cached("atendentes", lambda: self._atendentes_raw())

    async def _atendentes_raw(self) -> list[dict]:
        return _lista(await self._get("/api/v1/attendants/crm"))

    async def nome_atendente(self, attendant_id: str) -> Optional[str]:
        for a in await self.atendentes():
            if str(a.get("id")) == str(attendant_id) or str(a.get("userId")) == str(attendant_id):
                return a.get("name")
        return None

    async def lead(self, lead_id: str) -> dict:
        r = await self._get(f"/api/v1/leads/{lead_id}")
        return r.get("data") if isinstance(r, dict) and isinstance(r.get("data"), dict) else (r or {})

    async def negocios(self, take: int, skip: int, filtros: dict[str, str]) -> tuple[int, list[dict]]:
        params = {"take": take, "skip": skip, **{f"filter[{k}]": v for k, v in filtros.items()}}
        r = await self._get("/api/v1/businesses", params=params)
        count = r.get("count", 0) if isinstance(r, dict) else 0
        return int(count or 0), _lista(r)

    async def listar_negocios(self, filtros: dict[str, str], page_size: int):
        """Itera todas as páginas respeitando o limite de skip da API."""
        skip = 0
        while True:
            if skip > SKIP_MAXIMO:
                log("warning", "datacrazy_skip_maximo", skip=skip,
                    sugestao="Reduza a janela de dias (SYNC_DIAS) — a API devolve vazio acima de skip=10000")
                return
            count, dados = await self.negocios(page_size, skip, filtros)
            for item in dados:
                yield item
            skip += page_size
            if not dados or skip >= count:
                return


datacrazy = DataCrazyClient()
