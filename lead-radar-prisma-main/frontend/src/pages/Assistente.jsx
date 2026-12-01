import { useEffect, useState } from "react";
import { Loader2, Download, Save, Users } from "lucide-react";
import { toast } from "sonner";
import { api, errMsg, fmtData } from "@/lib/api";
import { PageHeader, Empty } from "@/components/PageHeader";
import { Button } from "@/components/ui/button";
import { Checkbox } from "@/components/ui/checkbox";
import { SyncCard, PollingCard } from "@/components/SyncPolling";

const Pipeline = ({ p, sel, toggleStage, toggleP }) => (
  <div className="rounded-md border" data-testid={`pipeline-${p.id}`}>
    <label className="flex items-center gap-3 border-b bg-secondary/50 px-4 py-3">
      <Checkbox checked={sel.pipelineIds.includes(p.id)} onCheckedChange={() => toggleP(p.id)} data-testid={`pipeline-check-${p.id}`} />
      <span className="font-medium">{p.nome}</span>
      <span className="ml-auto font-mono text-xs text-muted-foreground">{p.id}</span>
    </label>
    {p.etapas.map((e) => (
      <label key={e.id} className="flex items-center gap-3 px-4 py-2.5 text-sm hover:bg-secondary/40">
        <Checkbox checked={sel.stageIds.includes(e.id)} onCheckedChange={() => toggleStage(e)} data-testid={`stage-check-${e.id}`} />
        <span className="w-8 text-xs text-muted-foreground">#{e.index}</span>
        <span>{e.nome}</span>
        <span className="ml-auto font-mono text-xs text-muted-foreground">{e.id}</span>
      </label>
    ))}
  </div>
);

const toggle = (arr, v) => (arr.includes(v) ? arr.filter((x) => x !== v) : [...arr, v]);

export default function Assistente() {
  const [pipelines, setPipelines] = useState(null);
  const [atendentes, setAtendentes] = useState(null);
  const [sel, setSel] = useState({ pipelineIds: [], stageIds: [], stageNomes: [] });
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    api.get("/assistente/primeira-etapa").then((r) => setSel(r.data)).catch(() => {});
  }, []);

  const carregar = async () => {
    setLoading(true);
    try {
      const [p, a] = await Promise.all([api.get("/assistente/pipelines"), api.get("/assistente/atendentes")]);
      setPipelines(p.data);
      setAtendentes(a.data);
    } catch (e) {
      toast.error(errMsg(e));
    } finally {
      setLoading(false);
    }
  };

  const toggleStage = (e) => setSel((s) => {
    const ativo = s.stageIds.includes(e.id);
    return { ...s, stageIds: toggle(s.stageIds, e.id), stageNomes: ativo ? s.stageNomes.filter((n) => n !== e.nome) : [...s.stageNomes, e.nome] };
  });
  const toggleP = (id) => setSel((s) => ({ ...s, pipelineIds: toggle(s.pipelineIds, id) }));

  const salvar = async () => {
    try {
      await api.post("/assistente/primeira-etapa", sel);
      toast.success("Configuração da primeira etapa salva");
    } catch (e) {
      toast.error(errMsg(e));
    }
  };

  return (
    <div data-testid="assistente-page">
      <PageHeader title="Assistente de configuração" subtitle="Usa o token da API do DataCrazy para listar pipelines, etapas e atendentes.">
        <Button variant="outline" onClick={carregar} disabled={loading} className="gap-2" data-testid="assistente-carregar-btn">
          {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : <Download className="h-4 w-4" />} Carregar pipelines
        </Button>
        <Button onClick={salvar} className="pl-gradient gap-2 border-0" data-testid="assistente-salvar-btn"><Save className="h-4 w-4" /> Salvar configuração</Button>
      </PageHeader>
      <div className="grid gap-6 xl:grid-cols-[1.5fr_1fr]">
        <div className="lm-card p-5">
          <div className="lm-label mb-1">1. Pipeline e primeira etapa</div>
          <p className="mb-4 text-sm text-muted-foreground">Marque a pipeline monitorada e a etapa que é a primeira do funil.
            Salvo: {sel.stageNomes.length ? sel.stageNomes.join(", ") : "nenhuma (usando só o .env)"}</p>
          {pipelines === null ? <Empty testId="assistente-vazio">Clique em “Carregar pipelines”.</Empty> : (
            <div className="space-y-4">
              {pipelines.map((p) => <Pipeline key={p.id} p={p} sel={sel} toggleStage={toggleStage} toggleP={toggleP} />)}
            </div>
          )}
        </div>
        <div className="space-y-6">
          <div className="lm-card p-5" data-testid="atendentes-card">
            <div className="lm-label mb-3 flex items-center gap-2"><Users className="h-3.5 w-3.5" /> Atendentes (vendedores)</div>
            {atendentes === null ? <Empty>Carregue as pipelines para ver.</Empty> : (
              <ul className="divide-y text-sm">
                {atendentes.map((a) => <li key={a.id} className="flex justify-between gap-3 py-2"><span>{a.nome}</span><span className="font-mono text-xs text-muted-foreground">{a.id}</span></li>)}
              </ul>
            )}
          </div>
          <SyncCard />
          <PollingCard fmtData={fmtData} />
        </div>
      </div>
    </div>
  );
}
