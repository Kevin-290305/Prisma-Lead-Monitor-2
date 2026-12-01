# Publicar na Vercel (manual)

O repositório tem **duas pastas que viram dois projetos na Vercel**: `backend` (API) e `frontend` (painel). Publique primeiro o backend.

## 0. Antes de começar
1. Crie um banco gratuito no **MongoDB Atlas** (mongodb.com/atlas). Em *Network Access* libere `0.0.0.0/0` (a Vercel não tem IP fixo). Copie a connection string (`mongodb+srv://...`).
2. Suba este código no GitHub.

## 1. Projeto do BACKEND
1. Na Vercel: **Add New → Project** → escolha o repositório.
2. **Root Directory:** `backend`. Framework: **FastAPI** (detectado sozinho pelo `server.py`).
3. Em **Environment Variables**, cadastre as variáveis do `backend/.env.example`. Mínimo obrigatório:
   - `MONGODB_URI` (a string do Atlas) e `DB_NAME` (ex.: `leadmonitor`)
   - `WEBHOOK_SECRET`, `API_BEARER_TOKEN`, `JWT_SECRET`, `CRON_SECRET` (valores longos e aleatórios)
   - `PAINEL_USUARIO`, `PAINEL_SENHA`
   - `CORS_ORIGINS` = URL do painel (ex.: `https://prisma-painel.vercel.app`)
   - Depois: `OPENAI_API_KEY`, `EVOLUTION_*`, `GESTOR_WHATSAPP`, `DATACRAZY_API_TOKEN`
4. **Deploy**. Teste: `https://SEU-BACKEND.vercel.app/api/health` deve responder `{"status":"ok"...}`.

## 2. Projeto do FRONTEND (painel)
1. **Add New → Project** → mesmo repositório.
2. **Root Directory:** `frontend`. O `frontend/vercel.json` já define build (`CI=false yarn build`), pasta `build` e as rotas do painel.
3. Variável: `REACT_APP_BACKEND_URL` = `https://SEU-BACKEND.vercel.app` (sem barra no final).
4. **Deploy** e entre com `PAINEL_USUARIO` / `PAINEL_SENHA`.
5. Volte ao backend e ajuste `CORS_ORIGINS` com a URL final do painel → **Redeploy**.

## 3. Varredura a cada 30 minutos (importante)
Na Vercel não existe processo sempre ligado, então o agendador interno é **desligado automaticamente**. Escolha uma opção:

**Opção A — agendador externo gratuito (funciona em qualquer plano)**
Em cron-job.org (ou similar), crie uma tarefa a cada 30 min (`0,30 * * * *`):
- URL: `https://SEU-BACKEND.vercel.app/api/cron/varredura`
- Método: GET
- Header: `Authorization: Bearer SEU_CRON_SECRET`

Para o modo polling (se `POLLING_ENABLED=true`), crie outra tarefa a cada 2 min para `/api/cron/polling`.

**Opção B — Vercel Cron (exige plano Pro; no plano Hobby só roda 1x por dia)**
Crie `backend/vercel.json` assim e republique (a Vercel envia o `CRON_SECRET` sozinha):

```json
{
  "excludeFiles": "{tests/**,.env,**/__pycache__/**}",
  "crons": [
    { "path": "/api/cron/varredura", "schedule": "0,30 * * * *" },
    { "path": "/api/cron/polling", "schedule": "*/2 * * * *" }
  ]
}
```

O horário comercial é verificado pelo sistema no fuso `America/Sao_Paulo`, então o fuso UTC dos crons não atrapalha.

## 4. Webhook do DataCrazy
URL: `https://SEU-BACKEND.vercel.app/api/webhook/datacrazy` (veja `backend/GUIA.md`).

## Observações para serverless
- Use `async=false` (padrão do sync via comando) em chamadas manuais; tarefas em segundo plano podem ser interrompidas quando a resposta termina.
- O sync inicial de bases grandes pode passar do tempo máximo da função; reduza `SYNC_DIAS` se necessário.
