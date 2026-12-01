# Prisma Lead Monitor

Monitora os leads do CRM DataCrazy e envia relatórios executivos no WhatsApp do gestor a cada 30 minutos.

```
backend/    API FastAPI + MongoDB (webhook, varredura, IA, WhatsApp, painel)  -> projeto Vercel nº 2
frontend/   Painel React                                                       -> projeto Vercel nº 1
```

- Variáveis de ambiente: `backend/.env.example` e `frontend/.env.example` (os arquivos `.env` reais nunca vão para o git).
- Publicação na Vercel: veja `DEPLOY_VERCEL.md`.
- Implantação no DataCrazy: veja `backend/GUIA.md` (também no painel, em "Guia de Implantação").
- Testes: `cd backend && pip install -r requirements.txt -r requirements-dev.txt && python -m pytest tests/test_unit.py`
