"""Sync inicial pela linha de comando: cd backend && python -m monitor.scripts.sync_inicial"""
import asyncio
import json

from monitor.config import settings, validate_required
from monitor.routes.endpoints import carregar_runtime
from monitor.services.sync import executar_sync


async def main() -> None:
    validate_required(settings)
    await carregar_runtime()
    print(json.dumps(await executar_sync(), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    asyncio.run(main())
