import { Loader2, RefreshCcw } from "lucide-react";
import { toast } from "sonner";
import { api, errMsg, fmtData } from "@/lib/api";
import { useLoad } from "@/hooks/useLoad";
import { Button } from "@/components/ui/button";

const carregarSync = async () => (await api.get("/sync/status")).data;
const carregarPolling = async () => (await api.get("/polling/status")).data;

const Num = ({ label, v, testId }) => (
  <div className="rounded-md bg-secondary/60 p-3 text-center">
    <div className="text-xl font-semibold" data-testid={testId}>{v ?? 0}</div>
    <div className="text-[11px] text-muted-foreground">{label}</div>
  </div>
);

export const SyncCard = () => {
  const { data: s, reload } = useLoad(carregarSync, 3000);
  const iniciar = async () => {
    try {
      await api.post("/sync?async=true");
      toast.success("Sync iniciado");
      reload();
    } catch (e) {
      toast.error(errMsg(e));
    }
  };
  return (
    <div className="lm-card p-5" data-testid="sync-card">
      <div className="lm-label mb-1">2. Sync inicial</div>
      <p className="mb-4 text-sm text-muted-foreground">Importa negócios em aberto na primeira etapa. Rode antes de ativar o webhook.</p>
      <Button onClick={iniciar} disabled={s?.rodando} className="pl-gradient mb-4 w-full gap-2 border-0" data-testid="sync-iniciar-btn">
        {s?.rodando ? <Loader2 className="h-4 w-4 animate-spin" /> : <RefreshCcw className="h-4 w-4" />}
        {s?.rodando ? "Sincronizando..." : "Iniciar sync inicial"}
      </Button>
      <div className="grid grid-cols-3 gap-2">
        <Num label="Criados" v={s?.criados} testId="sync-criados" />
        <Num label="Já existiam" v={s?.jaExistiam} testId="sync-ja-existiam" />
        <Num label="Erros" v={s?.erros} testId="sync-erros" />
      </div>
      <p className="mt-3 text-xs text-muted-foreground" data-testid="sync-info">
        {s?.finalizadoEm ? `Último sync: ${fmtData(s.finalizadoEm)} · ${s.analisados} negócios analisados` : "Nenhum sync executado."}
      </p>
      {s?.erro && <p className="mt-2 rounded-md bg-red-50 px-3 py-2 text-xs text-red-700" data-testid="sync-erro">{s.erro}</p>}
    </div>
  );
};

export const PollingCard = () => {
  const { data: p } = useLoad(carregarPolling, 15000);
  return (
    <div className="lm-card p-5" data-testid="polling-card">
      <div className="lm-label mb-1">Plano B — modo polling</div>
      <p className="text-sm">{p?.ativo ? `Ativo a cada ${p.intervaloMin} min` : "Desligado (POLLING_ENABLED=false)"}</p>
      <p className="mt-1 text-xs text-muted-foreground">Última execução: {fmtData(p?.ultimaExecucao)} · {p?.processados ?? 0} processados · {p?.erros ?? 0} erros</p>
      {p?.ultimoErro && <p className="mt-2 text-xs text-red-700">{p.ultimoErro}</p>}
    </div>
  );
};
