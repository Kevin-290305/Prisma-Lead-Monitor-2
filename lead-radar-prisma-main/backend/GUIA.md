# Guia de Implantação — Prisma Lead Monitor

Este guia é para quem vai colocar o sistema para funcionar no DataCrazy da empresa, sem precisar saber programar. Siga na ordem.

> **Legenda:** ⚠️ **confirmar na sua conta** = não encontrei esse detalhe na documentação oficial do DataCrazy (docs.datacrazy.io / help.datacrazy.io). Confira na sua tela ou pergunte ao suporte do DataCrazy ou ao administrador da conta.

**Endereço do seu sistema:** `{{APP_URL}}`
**URL do webhook:** `{{APP_URL}}/api/webhook/datacrazy`

---

## 1. Pré-requisitos

1. Ter **perfil de administrador** no DataCrazy (necessário para criar chave de API e automações).
2. Confirmar se o **plano da empresa permite API e automações com requisição HTTP**. ⚠️ **confirmar na sua conta** — pergunte ao suporte do DataCrazy: "Meu plano permite chave de API e o bloco *Requisição HTTP* nas automações?".
3. O sistema já publicado com endereço **HTTPS** público (o endereço acima).
4. Ter o **número do WhatsApp do gestor** e uma **instância da Evolution API conectada** (QR Code lido), com URL, chave (apikey) e nome da instância em mãos.
5. (Opcional, recomendado) Uma **chave da OpenAI** para o texto ser escrito por IA. Sem ela, o relatório chega por template, com as mesmas seções.

---

## 2. Gerar o token da API do DataCrazy

Conforme a página oficial "Gerar chave" (docs.datacrazy.io/essencials/get-token):

1. Acesse `https://crm.datacrazy.io/config/api`.
2. Clique em **Criar nova chave**.
3. Dê um nome (ex.: `Prisma Lead Monitor`) e, se quiser, uma data de expiração.
4. **Copie a chave na hora** — ela aparece só uma vez.
5. Cadastre a chave no sistema como `DATACRAZY_API_TOKEN` (na plataforma onde o app está publicado, em *Secrets / variáveis de ambiente*) e republique.

**Teste a chave** (troque `SEU_TOKEN`):

```bash
curl -s https://api.g1.datacrazy.io/api/v1/pipelines \
  -H "Authorization: Bearer SEU_TOKEN"
```

Resposta esperada: um JSON com a lista das suas pipelines (funis), por exemplo `{"count": 2, "data": [{"id": "...", "name": "Vendas"}]}`. Se vier `401`, a chave está errada ou expirou.

> 🔒 **O token é uma senha.** Não envie por WhatsApp/e-mail, não coloque em planilhas e não mostre em prints. Se vazar, apague a chave no DataCrazy e gere outra.

---

## 3. Descobrir os IDs e escolher a PRIMEIRA ETAPA

Você não precisa copiar IDs à mão:

1. Entre no painel (`{{APP_URL}}`) e abra **Assistente de configuração**.
2. Clique em **Carregar pipelines**. O sistema mostra cada pipeline com suas etapas (nome, id e posição/index).
3. Marque a pipeline que será monitorada e a etapa que é a **primeira do funil** (ex.: "Novo Lead").
4. Clique em **Salvar configuração**. Pronto: o sistema passa a usar essa etapa como "primeira etapa".
5. Na mesma tela, em **Atendentes**, confira se os nomes dos vendedores estão corretos.

---

## 4. Sync inicial (carga dos leads que já existem)

Faça **antes** de ativar o webhook, para o sistema já conhecer os negócios abertos na primeira etapa.

1. No **Assistente de configuração**, clique em **Iniciar sync inicial**.
2. O sistema busca os negócios **em aberto** criados nos últimos 30 dias (`SYNC_DIAS`), filtra os que estão na primeira etapa e grava, sem apagar nada que o webhook já tenha gravado.
3. Ao final aparece: **criados**, **já existiam** e **erros**.
4. Abra o **Dashboard** e confira se os leads parados aparecem em "Leads críticos".

Alternativa por comando (técnico):

```bash
curl -s -X POST "{{APP_URL}}/api/sync?async=false" \
  -H "Authorization: Bearer SEU_API_BEARER_TOKEN"
```

---

## 5. Cadastrar o webhook no DataCrazy

O DataCrazy envia dados para sistemas externos pelo **editor de Automações**, usando o bloco **Requisição HTTP** (help.datacrazy.io — artigos "MCP Automações" e "Conexão Universal"). O gatilho **"Negócio entrou na etapa"** está documentado. Os demais gatilhos: ⚠️ **confirmar na sua conta**.

1. No DataCrazy, abra **Automações** e crie uma nova automação. ⚠️ **confirmar na sua conta** o caminho exato do menu.
2. Escolha o gatilho. Crie uma automação para cada evento abaixo (ou uma só, se o DataCrazy permitir vários gatilhos):
   - Negócio/lead **criado** ⚠️
   - Negócio **entrou na etapa** (movido de etapa) — documentado
   - **Atendente alterado** ⚠️
   - Negócio **ganho** ⚠️
   - Negócio **perdido** ⚠️
   - **Exclusão** ⚠️
3. Adicione o bloco **Requisição HTTP** e preencha:
   - **Método:** `POST`
   - **URL:** `{{APP_URL}}/api/webhook/datacrazy`
   - **Header:** `Content-Type: application/json`
   - **Header de autenticação:** `x-webhook-secret` com o valor do seu `WEBHOOK_SECRET`
     - Se não der para criar header personalizado, use a URL com o segredo: `{{APP_URL}}/api/webhook/datacrazy?secret=SEU_WEBHOOK_SECRET` — ⚠️ risco: o segredo pode aparecer em logs de terceiros. Prefira o header.
     - O DataCrazy permite guardar valores sensíveis em **Credenciais** e usar `${credentials.nomeDaChave}` (docs da Conexão Universal). ⚠️ **confirmar na sua conta** se isso vale também para o bloco de automação.
4. **Corpo (body)**: o DataCrazy permite montar o JSON com variáveis dinâmicas (ex.: `${lead.contactId}` aparece na documentação). Os nomes exatos das variáveis: ⚠️ **confirmar na sua conta** (no editor, use o seletor de variáveis). Campos mínimos:
   - tipo do evento, id do negócio, id do lead, nome do lead, telefone do lead, id e nome da etapa, id e nome do atendente, status do negócio, **valor total do negócio** (usado no gráfico de faturamento) e data de criação.

Exemplo de corpo (substitua cada `${...}` pela variável correspondente do DataCrazy):

```json
{
  "event": "business.stage_changed",
  "businessId": "${business.id}",
  "leadId": "${lead.id}",
  "lead": { "name": "${lead.name}", "phone": "${lead.phone}" },
  "stage": { "id": "${business.stageId}", "name": "${business.stageName}" },
  "attendant": { "id": "${business.attendantId}", "name": "${business.attendantName}" },
  "status": "${business.status}",
  "total": "${business.total}",
  "createdAt": "${business.createdAt}"
}
```

Use `"event"` com: `created` (criação), `stage_changed` (movimentação), `attendant_changed`, `won`, `lost` ou `deleted` (exclusão).

5. **Se o DataCrazy enviar só IDs** (sem nomes), tudo bem: o sistema completa nome, telefone, etapa e vendedor pela API — por isso o token do passo 2 é importante.
6. Salve e **ative** a automação (automações criadas pela IA do DataCrazy começam desativadas).

Teste rápido do webhook (simula um lead novo):

```bash
curl -s -X POST "{{APP_URL}}/api/webhook/datacrazy" \
  -H "Content-Type: application/json" \
  -H "x-webhook-secret: SEU_WEBHOOK_SECRET" \
  -d '{"event":"created","businessId":"teste-1","leadId":"lead-teste-1","lead":{"name":"Lead Teste","phone":"11999990000"},"stage":{"name":"Novo Lead"},"attendant":{"name":"Vendedor Teste"},"status":"in_process"}'
```

---

## 6. Teste ponta a ponta

1. Crie um **lead de teste** no DataCrazy, na primeira etapa.
2. No painel, abra o **Dashboard**: o total de "leads monitorados" aumenta e o lead aparece em **Novos leads**. Após 30 min parado, ele vira **crítico**.
3. **Mova** o lead para a próxima etapa. No Dashboard ele sai dos críticos e entra em **Avanços no funil**.
4. Clique em **Executar varredura agora**, marque **Ignorar horário comercial** e confirme.
5. Confira a mensagem no WhatsApp e, no painel, em **Histórico de varreduras** (status do envio e origem do texto).

---

## 7. Solução de problemas

| Sintoma | Causa provável | O que fazer |
|---|---|---|
| Webhook retorna **401** | Segredo errado ou ausente | Confira o header `x-webhook-secret` (ou `?secret=`) com o `WEBHOOK_SECRET` exato, sem espaços |
| Nada chega ao sistema | Automação desativada, URL errada ou plano sem requisição HTTP | Verifique se a automação está ativa e a URL termina em `/api/webhook/datacrazy`; veja se o total de leads do **Dashboard** aumenta; se nada aparecer, use o **modo polling** (item 9) |
| Lead chega mas não vira crítico | Etapa não reconhecida como primeira | Confira o nome da etapa no **Assistente de configuração** ou em **Configurações → Primeira etapa**; lembre que só vira crítico após o limite de atraso |
| Vendedor aparece "Sem vendedor" | Payload sem atendente e sem token da API | Inclua o atendente no corpo ou configure `DATACRAZY_API_TOKEN`; confira a lista de **Atendentes** |
| Relatório não chega no WhatsApp | Evolution não configurada, instância desconectada ou número errado | Veja o **status do envio** no histórico; reconecte a instância (QR Code); confira `GESTOR_WHATSAPP` |
| Relatório chega só por template | OpenAI sem chave, sem crédito ou fora do ar | Veja o campo de erro da IA no histórico; confira `OPENAI_API_KEY` e o saldo na OpenAI |
| Varredura "ignorada" | Fora do horário comercial | Normal. Para testar, use **Ignorar horário comercial** |
| Erro **429** do DataCrazy | Limite de requisições da API | O sistema já espera e tenta de novo; se persistir, reduza `SYNC_DIAS` ou aumente `POLLING_INTERVALO_MIN` |

---

## 8. Checklist de go-live

1. ☐ Token da API gerado e cadastrado (`DATACRAZY_API_TOKEN`).
2. ☐ Pipelines e etapas carregadas no Assistente.
3. ☐ Primeira etapa escolhida e salva.
4. ☐ Sync inicial executado e conferido no Dashboard.
5. ☐ Webhook/automações criados e ativos no DataCrazy.
6. ☐ Teste com **o seu número** em `GESTOR_WHATSAPP`.
7. ☐ Trocar para o **número do gestor**.
8. ☐ Horário comercial ativo (`HORARIO_COMERCIAL_ATIVO=true`).

**Como trocar o número do gestor depois:** altere `GESTOR_WHATSAPP` nos *Secrets / variáveis de ambiente* da plataforma (vários números separados por vírgula, ex.: `11999998888,21988887777`) e **republique**.

---

## 9. Plano B — modo polling

Use quando o DataCrazy não conseguir disparar webhooks ou o corpo vier incompleto.

1. Defina `POLLING_ENABLED=true` (e, se quiser, `POLLING_INTERVALO_MIN=2`) e republique.
2. A cada intervalo, o sistema consulta os negócios em aberto movidos desde a última execução e passa cada um pelo **mesmo processamento do webhook**.
3. O status (última execução e quantidade processada) aparece no **Dashboard** e no **Assistente**.

**Qual usar?**
- **Só webhook:** mais imediato e leve. Recomendado quando a automação funciona.
- **Só polling:** quando não há webhook. Atraso de até alguns minutos. Obs.: o polling só enxerga negócios **em aberto**; ganhos/perdidos não são vistos.
- **Os dois juntos:** mais seguro — o processamento é idempotente, então um evento repetido não duplica leads.

---

## Referência técnica (para o time de TI)

Disparo manual da varredura:

```bash
curl -s -X POST "{{APP_URL}}/api/executar-varredura?force=true" \
  -H "Authorization: Bearer SEU_API_BEARER_TOKEN"
```

Negócio só com IDs (o sistema completa pela API):

```bash
curl -s -X POST "{{APP_URL}}/api/webhook/datacrazy" \
  -H "Content-Type: application/json" -H "x-webhook-secret: SEU_WEBHOOK_SECRET" \
  -d '{"event":"stage_changed","id":"ID_DO_NEGOCIO","leadId":"ID_DO_LEAD","stageId":"ID_DA_ETAPA","attendantId":"ID_DO_ATENDENTE","status":"in_process"}'
```

Saúde do sistema: `{{APP_URL}}/api/health`
