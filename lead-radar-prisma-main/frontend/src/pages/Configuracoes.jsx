import { useEffect, useState } from "react";
import { Building2, Timer, Briefcase, MessageCircle, Filter, Database, Plug, Save, Loader2 } from "lucide-react";
import { toast } from "sonner";
import { api, errMsg } from "@/lib/api";
import { PageHeader } from "@/components/PageHeader";
import { SimNao } from "@/components/Badges";
import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button";
import { Secao, Linha, Numero, Chave, Opcoes, Lista } from "@/components/ConfigFields";

const DIAS = ["Dom", "Seg", "Ter", "Qua", "Qui", "Sex", "Sáb"];
const FREQ = [[15, "15 min"], [30, "30 min"], [60, "1 hora"], [120, "2 horas"]];

const erroValidacao = (e) => {
  const d = e?.response?.data?.detail;
  return Array.isArray(d) ? d.map((x) => x.msg.replace("Value error, ", "")).join(" · ") : errMsg(e);
};

const Integracoes = ({ i }) => (
  <Secao icon={Plug} titulo="Integrações" descricao="Somente leitura. As chaves são cadastradas pela equipe técnica e nunca aparecem aqui." testId="config-integracoes">
    <Linha label={`OpenAI (${i.openai.modelo})`}><SimNao ok={i.openai.configurada} /></Linha>
    <Linha label="Evolution API (WhatsApp)"><SimNao ok={i.evolution.configurada} /></Linha>
    <Linha label="API do DataCrazy"><SimNao ok={i.datacrazy.configurada} /></Linha>
  </Secao>
);

export default function Configuracoes() {
  const [v, setV] = useState(null);
  const [integ, setInteg] = useState(null);
  const [salvando, setSalvando] = useState(false);

  useEffect(() => {
    api.get("/ajustes").then((r) => setV(r.data.valores)).catch((e) => toast.error(errMsg(e)));
    api.get("/configuracoes").then((r) => setInteg(r.data.integracoes)).catch(() => {});
  }, []);

  if (!v) return null;
  const set = (k) => (val) => setV((s) => ({ ...s, [k]: val }));
  const toggleDia = (d) => set("horarioDias")(v.horarioDias.includes(d) ? v.horarioDias.filter((x) => x !== d) : [...v.horarioDias, d].sort());

  const salvar = async () => {
    setSalvando(true);
    try {
      const { data } = await api.put("/ajustes", v);
      setV(data.valores);
      toast.success("Configurações salvas e aplicadas");
      window.dispatchEvent(new Event("lm:refresh"));
    } catch (e) {
      toast.error(erroValidacao(e));
    } finally {
      setSalvando(false);
    }
  };

  return (
    <div className="pb-24" data-testid="configuracoes-page">
      <PageHeader title="Configurações" subtitle="Ajuste o funcionamento do sistema. As mudanças valem assim que você salvar." />
      <div className="grid gap-6 xl:grid-cols-2">
        <Secao icon={Building2} titulo="Empresa" testId="config-empresa">
          <Linha label="Nome da empresa" ajuda="Aparece no título dos relatórios do WhatsApp">
            <Input value={v.nomeEmpresa} onChange={(e) => set("nomeEmpresa")(e.target.value)} className="w-64" data-testid="cfg-nome-empresa" />
          </Linha>
        </Secao>
        <Secao icon={Briefcase} titulo="Horário comercial" descricao="Fora deste horário as varreduras automáticas não enviam nada." testId="config-horario">
          <Linha label="Respeitar horário comercial"><Chave checked={v.horarioAtivo} onChange={set("horarioAtivo")} testId="cfg-horario-ativo" /></Linha>
          <Linha label="Início e término do expediente" ajuda="Os horários exatos contam como dentro">
            <div className="flex items-center gap-2">
              <Input type="time" value={v.horarioInicio} onChange={(e) => set("horarioInicio")(e.target.value)} className="w-28" data-testid="cfg-horario-inicio" />
              <span className="text-xs text-muted-foreground">até</span>
              <Input type="time" value={v.horarioFim} onChange={(e) => set("horarioFim")(e.target.value)} className="w-28" data-testid="cfg-horario-fim" />
            </div>
          </Linha>
          <Linha label="Dias de funcionamento">
            <div className="flex flex-wrap gap-1.5" data-testid="cfg-dias">
              {DIAS.map((d, i) => (
                <button key={d} type="button" onClick={() => toggleDia(i)} data-testid={`cfg-dia-${i}`}
                  className={`h-9 w-11 rounded-lg border text-xs font-medium transition-colors ${v.horarioDias.includes(i) ? "pl-gradient border-transparent" : "text-muted-foreground hover:bg-secondary"}`}>{d}</button>
              ))}
            </div>
          </Linha>
        </Secao>
        <Secao icon={Timer} titulo="Varredura e relatório" descricao="Quando e como o relatório é gerado." testId="config-varredura">
          <Linha label="Varredura automática"><Chave checked={v.cronAtivo} onChange={set("cronAtivo")} testId="cfg-cron-ativo" /></Linha>
          <Linha label="Frequência"><Opcoes opcoes={FREQ} value={v.intervaloVarreduraMin} onChange={set("intervaloVarreduraMin")} testId="cfg-frequencia" /></Linha>
          <Linha label="Janela de análise" ajuda="Período considerado para novos leads e avanços"><Numero value={v.janelaMinutos} onChange={set("janelaMinutos")} min={5} max={240} sufixo="min" testId="cfg-janela" /></Linha>
          <Linha label="Limite de atraso" ajuda="Tempo parado na primeira etapa para virar crítico"><Numero value={v.limiteAtrasoMinutos} onChange={set("limiteAtrasoMinutos")} min={5} max={1440} sufixo="min" testId="cfg-limite-atraso" /></Linha>
          <Linha label="Ignorar críticos com mais de" ajuda="0 = mostrar todos"><Numero value={v.criticosMaxHoras} onChange={set("criticosMaxHoras")} min={0} max={720} sufixo="horas" testId="cfg-max-horas" /></Linha>
          <Linha label="Leads detalhados" ajuda="Quantos aparecem com nome e telefone"><Numero value={v.maxLeadsDetalhados} onChange={set("maxLeadsDetalhados")} min={5} max={100} sufixo="leads" testId="cfg-max-leads" /></Linha>
        </Secao>
        <Secao icon={MessageCircle} titulo="WhatsApp do gestor" descricao="Números que recebem o relatório. Use DDD + número; o 55 é colocado sozinho." testId="config-whatsapp">
          <Lista itens={v.gestorWhatsapp} onChange={set("gestorWhatsapp")} placeholder="Ex.: 11999998888" testId="cfg-gestor" />
        </Secao>
        <Secao icon={Filter} titulo="Primeira etapa do funil" descricao="Etapas onde o lead ainda não foi atendido." testId="config-primeira-etapa">
          <Linha label="Nomes das etapas" ajuda="Maiúsculas e acentos não importam">
            <Lista itens={v.primeiraEtapaNomes} onChange={set("primeiraEtapaNomes")} placeholder="Ex.: Novo Lead" testId="cfg-etapas" />
          </Linha>
          <Linha label="Usar a 1ª posição do funil" ajuda="Considera a etapa de posição 0 no DataCrazy"><Chave checked={v.usarIndiceZero} onChange={set("usarIndiceZero")} testId="cfg-indice-zero" /></Linha>
        </Secao>
        <Secao icon={Database} titulo="Polling, sync e dados" testId="config-dados">
          <Linha label="Modo polling (plano B)" ajuda="Busca negócios no DataCrazy sem depender do webhook"><Chave checked={v.pollingAtivo} onChange={set("pollingAtivo")} testId="cfg-polling-ativo" /></Linha>
          <Linha label="Intervalo do polling"><Numero value={v.pollingIntervaloMin} onChange={set("pollingIntervaloMin")} min={1} max={60} sufixo="min" testId="cfg-polling-intervalo" /></Linha>
          <Linha label="Dias do sync inicial"><Numero value={v.syncDias} onChange={set("syncDias")} min={1} max={365} sufixo="dias" testId="cfg-sync-dias" /></Linha>
          <Linha label="Apagar leads parados há" ajuda="Remoção automática sem movimentação"><Numero value={v.leadTtlDias} onChange={set("leadTtlDias")} min={7} max={365} sufixo="dias" testId="cfg-ttl" /></Linha>
        </Secao>
        {integ && <Integracoes i={integ} />}
      </div>
      <div className="fixed inset-x-0 bottom-0 z-30 border-t bg-white/85 backdrop-blur-md md:left-64">
        <div className="mx-auto flex max-w-[1400px] items-center justify-end gap-3 px-4 py-3 md:px-8">
          <span className="hidden text-xs text-muted-foreground sm:block">As alterações valem imediatamente após salvar.</span>
          <Button onClick={salvar} disabled={salvando} className="pl-gradient gap-2 rounded-full border-0 px-6" data-testid="cfg-salvar-btn">
            {salvando ? <Loader2 className="h-4 w-4 animate-spin" /> : <Save className="h-4 w-4" />} Salvar alterações
          </Button>
        </div>
      </div>
    </div>
  );
}
