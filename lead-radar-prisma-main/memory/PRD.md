# PRD — DataCrazy Lead Monitor

## Original problem statement
(Resumo fiel do pedido do usuário, em pt-BR) Construir o "DataCrazy Lead Monitor": recebe eventos do CRM DataCrazy por webhook (POST /webhook/datacrazy, protegido por segredo em x-webhook-secret / Bearer / ?secret=), mantém o estado de cada lead/negócio no MongoDB (coleção leads com TTL, índices compostos), e a cada 30 min (cron "0,30 * * * *", America/Sao_Paulo, horário comercial configurável) identifica leads críticos (primeira etapa há >= 30 min), novos (últimos 30 min) e avanços (saíram da primeira etapa, exceto lost). Gera relatório executivo por IA (OpenAI gpt-4o-mini, temp 0.2, max_tokens 800, formato WhatsApp) com fallback por template e mensagem curta padrão sem IA quando não há críticos nem novos; envia pela Evolution API (v1/v2, retry, divisão >3500 chars, vários números). Cliente da API REST DataCrazy (cache 10 min, retry/backoff, tolerância), sync inicial (somente criar), modo polling (Plano B), painel web com login simples por env: Dashboard, Histórico de varreduras, Executar varredura agora (ignorar horário), Configurações (somente leitura), Assistente de configuração (pipelines/etapas/atendentes, salvar primeira etapa), Eventos recebidos (últimos 50 payloads), Guia de Implantação (página + GUIA.md com regra de honestidade ⚠️). Testes automatizados, /health, encerramento gracioso, .env.example documentado.
Escolhas do usuário: chave própria da OpenAI (configurar depois — usuário pediu ajuda para obter); Evolution e token DataCrazy configurar depois.

## Architecture
- Backend FastAPI (`/app/backend/server.py` + pacote `monitor/`: config, db, models, utils, services, jobs, middlewares, routes, scripts), MongoDB (motor), APScheduler (cron + polling), httpx para OpenAI/Evolution/DataCrazy.
- Collections: leads, varreduras, eventos (últimos 50), configuracoes (primeira_etapa, sync, polling), travas (lock da varredura).
- Frontend React + shadcn + recharts + react-markdown. Login JWT (HS256) com PAINEL_USUARIO/PAINEL_SENHA.
- Rotas públicas via ingress só com /api: webhook público = /api/webhook/datacrazy.

## User personas
- Gestor comercial (recebe WhatsApp, olha o dashboard).
- Implantador não técnico (segue o guia, usa assistente e sync).

## What's been implemented (2026-11-20)
- Webhook resiliente, upsert idempotente, enriquecimento pela API, regra da primeira etapa (ids, nomes sem acento, índice 0).
- Varredura com trava, horário comercial, agrupamento por vendedor, IA/template/padrão, envio Evolution.
- Sync inicial, polling, assistente, eventos, guia com URL real, painel completo.
- 15 testes unitários (pytest) + teste e2e do testing agent (100% backend).
- Fixes pós-teste: lead que volta à primeira etapa reinicia entrouEm; classificação de evento "moved" antes de "new"; horários do painel em America/Sao_Paulo.

- 2026-11-24: Rebrand Prisma (logo, cores azul/roxo), login interativo, segredos rotacionados + histórico git limpo, estrutura Vercel (frontend/vercel.json, backend/vercel.json, /api/cron/*, DEPLOY_VERCEL.md).
- 2026-11-25: Chip "Insights com IA" no login; gráfico de Faturamento no Dashboard (GET /api/faturamento, soma do `total` dos negócios ganhos por dia; campos valor/ganhoEm no lead).
- 2026-11-27: Removida aba Eventos; "Guia de Ensino do Sistema" (abas ensino + implantação, GUIA_SISTEMA.md); Configurações editáveis (PUT /api/ajustes, persistidas no Mongo, reagenda cron/polling); faturamento por data exata/período (inicio/fim); nova barra de status interativa com contagem regressiva.

## Prioritized backlog
- P0: Configurar OPENAI_API_KEY, Evolution (URL/KEY/INSTANCE/GESTOR_WHATSAPP), DATACRAZY_API_TOKEN e validar com dados reais.
- P1: Confirmar nomes de gatilhos/variáveis de automação no DataCrazy (marcados ⚠️ no guia).
- P2: Botão copiar do guia com tratamento de erro; duração em ms no histórico.

## Next tasks
- Ajudar o usuário a gerar a chave OpenAI e cadastrá-la; testar envio real no WhatsApp.
