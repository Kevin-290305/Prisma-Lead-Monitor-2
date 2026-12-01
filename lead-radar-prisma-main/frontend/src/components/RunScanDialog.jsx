import { useState } from "react";
import { Play, Loader2 } from "lucide-react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Switch } from "@/components/ui/switch";
import { Label } from "@/components/ui/label";
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogDescription, DialogTrigger } from "@/components/ui/dialog";
import { api, errMsg } from "@/lib/api";
import { WhatsPreview } from "@/components/WhatsPreview";
import { EnvioBadge, OrigemBadge } from "@/components/Badges";

export const RunScanDialog = () => {
  const [open, setOpen] = useState(false);
  const [force, setForce] = useState(true);
  const [loading, setLoading] = useState(false);
  const [res, setRes] = useState(null);

  const rodar = async () => {
    setLoading(true);
    setRes(null);
    try {
      const { data } = await api.post(`/executar-varredura?force=${force}`);
      setRes(data);
      toast.success(data.status === "ignorada" ? "Varredura ignorada (fora do horário comercial)" : "Varredura concluída");
      window.dispatchEvent(new Event("lm:refresh"));
    } catch (e) {
      toast.error(errMsg(e) || "Falha ao executar");
    } finally {
      setLoading(false);
    }
  };

  return (
    <Dialog open={open} onOpenChange={(v) => { setOpen(v); if (!v) setRes(null); }}>
      <DialogTrigger asChild>
        <Button data-testid="run-scan-open-btn" className="pl-gradient gap-2 rounded-full border-0 px-5">
          <Play className="h-4 w-4" /> Executar varredura agora
        </Button>
      </DialogTrigger>
      <DialogContent className="max-h-[90vh] overflow-y-auto sm:max-w-lg">
        <DialogHeader>
          <DialogTitle>Executar varredura agora</DialogTitle>
          <DialogDescription>Gera o relatório com os dados atuais e envia ao WhatsApp do gestor.</DialogDescription>
        </DialogHeader>
        <div className="flex items-center justify-between rounded-md border p-3">
          <Label htmlFor="force" className="text-sm">Ignorar horário comercial</Label>
          <Switch id="force" checked={force} onCheckedChange={setForce} data-testid="run-scan-force-switch" />
        </div>
        <Button onClick={rodar} disabled={loading} data-testid="run-scan-confirm-btn" className="pl-gradient w-full gap-2 border-0">
          {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : <Play className="h-4 w-4" />}
          {loading ? "Executando..." : "Executar"}
        </Button>
        {res && (
          <div className="space-y-3 lm-fade" data-testid="run-scan-result">
            <div className="flex flex-wrap gap-2 text-sm">
              <span className="text-muted-foreground">Status: <b className="text-foreground">{res.status}</b></span>
              {res.origemTexto && <OrigemBadge v={res.origemTexto} />}
              {res.statusEnvio && <EnvioBadge v={res.statusEnvio} />}
            </div>
            {res.motivo && <p className="text-sm text-muted-foreground">{res.motivo}</p>}
            {res.mensagem && <WhatsPreview texto={res.mensagem} />}
          </div>
        )}
      </DialogContent>
    </Dialog>
  );
};
