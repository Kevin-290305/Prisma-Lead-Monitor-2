# Guia de Ensino do Sistema — Prisma Lead Monitor

Este guia explica **cada módulo do painel**, para que serve e como usar no dia a dia. Para colocar o sistema para funcionar no DataCrazy pela primeira vez, veja a aba **Implantação no DataCrazy**.

---

## Como o sistema funciona (visão geral)

1. Cada vez que um lead ou negócio é criado, movido, ganho, perdido ou excluído no DataCrazy, o CRM avisa o sistema (webhook).
2. O sistema guarda a situação atual de cada lead: etapa, vendedor, valor e há quanto tempo está parado.
3. De tempos em tempos (padrão: a cada 30 minutos, dentro do horário comercial), ele faz uma **varredura**: procura leads parados, leads novos e avanços no funil.
4. Com esses números, a IA escreve um **relatório curto** e o sistema envia para o **WhatsApp do gestor**.

### Conceitos importantes

| Termo | O que significa |
|---|---|
| **Primeira etapa** | A etapa de entrada do funil (ex.: "Novo Lead"). É onde o lead ainda não foi atendido. |
| **Lead crítico** | Lead que está na primeira etapa há mais tempo que o **limite de atraso** (padrão 30 min). É quem precisa de atenção agora. |
| **Novo lead** | Lead que entrou dentro da **janela de análise** (padrão: últimos 30 min). |
| **Avanço no funil** | Lead que saiu da primeira etapa dentro da janela. Negócios **perdidos** não contam como avanço. |
| **Varredura** | A análise automática que gera e envia o relatório. |
| **Horário comercial** | Período em que as varreduras automáticas acontecem. Fora dele, nada é enviado. |

---

## 1. Login

- Entre com o e-mail e a senha do painel.
- A sessão dura 12 horas. Depois disso, o sistema pede login de novo.
- Após 5 senhas erradas seguidas, o acesso fica bloqueado por 15 minutos (proteção contra tentativas).
- Para sair, use **Sair** no fim do menu lateral.

---

## 2. Dashboard

É a tela principal. Atualiza sozinha a cada 30 segundos.

**Barra de status (topo)**
- **Próxima varredura:** contagem regressiva até o próximo relatório automático. A barra mostra quanto falta do intervalo.
- **Expediente:** mostra se o sistema está dentro do horário comercial (verde) ou fora (âmbar) e o horário configurado.
- **Polling:** mostra se o plano B (busca automática no DataCrazy) está ligado. Clique para ir às Configurações.

**Cartões de números**
- **Leads críticos agora**, **Novos leads** e **Avanços no funil**, com a regra de cada um logo abaixo.

**Faturamento**
- Soma do **valor dos negócios ganhos** por dia.
- Escolha **7, 30 ou 90 dias** ou clique em **Escolher datas** para ver um dia exato ou um período (de tal data a tal data).
- Mostra: total faturado, quantidade de negócios ganhos, ticket médio e o valor ainda **em negociação**.
- Para funcionar, o DataCrazy precisa enviar o valor do negócio (campo `total`) no webhook.

**Tabelas**
- **Leads críticos agora:** nome, telefone, tempo parado e vendedor, dos mais antigos para os mais novos. Cores: âmbar = passou do limite; vermelho = mais de 2 horas.
- **Críticos por vendedor:** gráfico que mostra quem está com mais leads parados.
- **Novos leads** e **Avanços no funil**: o que aconteceu na última janela.

**Último relatório**
- Pré-visualização da última mensagem gerada, como aparece no WhatsApp, com a origem do texto e o status do envio.

---

## 3. Executar varredura agora (botão no topo)

- Gera o relatório **na hora**, com os dados atuais, e envia para o WhatsApp do gestor.
- **Ignorar horário comercial:** ligado = envia mesmo fora do expediente (útil para testes).
- O resultado aparece na própria janela, com a pré-visualização da mensagem.

---

## 4. Histórico de varreduras

Lista de todas as varreduras (automáticas e manuais). Clique em uma linha para ver a mensagem enviada.

| Coluna | Significado |
|---|---|
| **Disparo** | **Cron** = automática; **Manual** = pelo botão. |
| **Status** | **Concluída**, **Ignorada** (fora do horário comercial) ou **Erro**. |
| **Críticos / Novos / Avanços** | Números encontrados naquela varredura. |
| **Texto** | **IA** = escrito pela OpenAI; **Template** = modelo pronto (quando a IA falha ou não tem chave); **Mensagem padrão** = aviso curto quando não há críticos nem novos (sem usar IA). |
| **Envio** | **Enviado**, **Parcial** (algum número falhou), **Falhou** ou **WhatsApp não configurado**. |
| **Duração** | Tempo que a varredura levou. |

---

## 5. Assistente de configuração

Usado na implantação e quando o funil mudar. Precisa do token da API do DataCrazy.

1. **Carregar pipelines:** lista os funis e as etapas (com nome, posição e id).
2. Marque o funil monitorado e a **primeira etapa** e clique em **Salvar configuração**.
3. **Atendentes:** confira se os nomes dos vendedores estão corretos.
4. **Sync inicial:** traz para o sistema os negócios que já estavam abertos na primeira etapa. Mostra quantos foram **criados**, quantos **já existiam** e quantos deram **erro**.
5. **Plano B — polling:** mostra quando foi a última busca automática e quantos negócios ela processou.

---

## 6. Configurações

Aqui o sócio ajusta o funcionamento **sem precisar de programador**. Clique em **Salvar alterações** no fim. As mudanças valem na hora.

**Empresa**
- **Nome da empresa:** aparece no título dos relatórios do WhatsApp.

**Varredura e relatório**
- **Varredura automática:** liga ou desliga o envio automático.
- **Frequência:** a cada 15 min, 30 min, 1 hora ou 2 horas.
- **Janela de análise:** quantos minutos para trás contam como "novos" e "avanços". O ideal é igual à frequência.
- **Limite de atraso:** depois de quantos minutos parado na primeira etapa o lead vira crítico.
- **Ignorar críticos com mais de (horas):** esconde leads esquecidos há muito tempo (0 = mostrar todos).
- **Leads detalhados:** quantos leads aparecem com nome e telefone (os demais entram só na contagem).

**Horário comercial**
- **Respeitar horário comercial:** se desligado, envia a qualquer hora.
- **Início e término do expediente** (os horários exatos contam como dentro).
- **Dias de funcionamento:** marque os dias da semana.

**WhatsApp do gestor**
- Adicione um ou mais números com DDD. O sistema coloca o 55 do Brasil sozinho.

**Primeira etapa do funil**
- Nomes das etapas consideradas "primeira etapa" (maiúsculas e acentos não importam).
- **Usar a 1ª posição do funil:** considera como primeira etapa aquela na posição 0 do funil no DataCrazy.

**Polling, sync e dados**
- **Modo polling (plano B)** e de quantos em quantos minutos ele roda.
- **Dias do sync inicial:** até quantos dias para trás o sync busca negócios.
- **Apagar leads parados há (dias):** leads sem nenhuma movimentação por esse tempo são removidos automaticamente.

**Integrações (somente leitura)**
- Mostra se OpenAI, Evolution (WhatsApp) e API do DataCrazy estão configuradas. As chaves nunca aparecem no painel e são cadastradas pela equipe técnica.

---

## 7. O relatório no WhatsApp

Cada relatório tem estas partes:
- **Título** com a empresa, a data e a hora.
- 🚨 **Leads críticos:** total, vendedores do pior para o melhor e até 5 leads com nome, telefone, tempo e vendedor ("+N leads não listados" quando houver mais).
- 🆕 **Novos leads:** total e por vendedor.
- ✅ **Avanços no funil:** quantidade.
- 🎯 **Gargalo:** a ação recomendada.

Se não houver críticos nem novos, chega só uma mensagem curta, sem usar IA.

---

## 8. Dúvidas rápidas

- **Não chegou relatório?** Veja no Histórico se a varredura foi **Ignorada** (fora do horário) ou se o envio **Falhou**.
- **O relatório veio como "Template"?** A IA não respondeu; o conteúdo é o mesmo, só a escrita é mais simples.
- **Vendedor aparece "Sem vendedor"?** O DataCrazy não enviou o atendente; confira no Assistente.
- **Quero mudar o horário ou a frequência:** vá em **Configurações** e salve.
