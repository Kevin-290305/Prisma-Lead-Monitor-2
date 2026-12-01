import asyncio
import json

import httpx

from monitor.config import settings
from monitor.utils.text import limpar_markdown_whatsapp

OPENAI_URL = "https://api.openai.com/v1/chat/completions"

SYSTEM_PROMPT = """Você é um analista de operações comerciais que escreve para o gestor de vendas, em português do Brasil, um texto pronto para colar no WhatsApp.
Regras de formato:
- Use somente o negrito do WhatsApp com UM asterisco (*texto*). Nunca use **, #, tabelas ou links em markdown.
- Máximo de aproximadamente 1.400 caracteres. Emojis com moderação.
Estrutura obrigatória, nesta ordem:
1. Título em negrito com a data e hora do relatório.
2. 🚨 Leads críticos: total; vendedores do pior para o melhor (quantidade e tempo do mais antigo); até os 5 piores leads com nome, telefone, tempo parado e vendedor; se houver mais, escreva "+N leads não listados".
3. 🆕 Novos leads: total e distribuição por vendedor.
4. ✅ Avanços no funil: quantidade.
5. 🎯 Gargalo: 1 ou 2 linhas com a ação recomendada.
Use apenas números e nomes presentes nos dados. Não invente nada."""


async def gerar_relatorio_ia(dados: dict) -> str:
    """Retorna o texto limpo. Levanta exceção em falha, timeout ou resposta vazia."""
    if not settings.openai_configurada:
        raise RuntimeError("OPENAI_API_KEY não configurada")
    timeout_s = settings.openai_timeout_ms / 1000
    corpo = {
        "model": settings.openai_model,
        "temperature": 0.2,
        "max_tokens": 800,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": "Dados da varredura (JSON):\n" + json.dumps(dados, ensure_ascii=False)},
        ],
    }

    async def chamar() -> str:
        async with httpx.AsyncClient(timeout=timeout_s) as http:
            r = await http.post(OPENAI_URL, json=corpo, headers={"Authorization": f"Bearer {settings.openai_api_key}"})
            if r.status_code >= 400:
                raise RuntimeError(f"OpenAI HTTP {r.status_code}: {r.text[:200]}")
            return r.json()["choices"][0]["message"]["content"] or ""

    texto = await asyncio.wait_for(chamar(), timeout=timeout_s + 2)
    texto = limpar_markdown_whatsapp(texto)
    if not texto:
        raise RuntimeError("OpenAI devolveu resposta vazia")
    return texto
