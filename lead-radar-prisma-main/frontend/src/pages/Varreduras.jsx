import { useState } from "react";
import { api, fmtData } from "@/lib/api";
import { useLoad } from "@/hooks/useLoad";
import { PageHeader, Empty } from "@/components/PageHeader";
import { EnvioBadge, OrigemBadge } from "@/components/Badges";
import { WhatsPreview } from "@/components/WhatsPreview";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogDescription } from "@/components/ui/dialog";

const carregar = async () => (await api.get("/varreduras?limit=100")).data;

const STATUS = { concluida: "Concluída", ignorada: "Ignorada", erro: "Erro" };

const Detalhe = ({ v, onClose }) => (
  <Dialog open={!!v} onOpenChange={(o) => !o && onClose()}>
    <DialogContent className="max-h-[90vh] overflow-y-auto sm:max-w-lg" data-testid="varredura-detalhe">
      <DialogHeader>
        <DialogTitle>Varredura de {fmtData(v?.iniciadaEm)}</DialogTitle>
        <DialogDescription>{v?.gatilho === "cron" ? "Disparada pelo agendador" : "Disparada manualmente"}{v?.force ? " · ignorou horário comercial" : ""}</DialogDescription>
      </DialogHeader>
      {v?.motivo && <p className="text-sm text-muted-foreground">Motivo: {v.motivo}</p>}
      {v?.erroIA && <p className="rounded-md bg-amber-50 px-3 py-2 text-xs text-amber-900">IA indisponível: {v.erroIA}</p>}
      {v?.envioDetalhes?.map((d, i) => (
        <p key={i} className="text-xs text-muted-foreground">{d.numero ? `${d.numero}: ${d.ok ? "ok" : d.erro}` : d.erro}</p>
      ))}
      {v?.mensagem && <WhatsPreview texto={v.mensagem} />}
    </DialogContent>
  </Dialog>
);

export default function Varreduras() {
  const { data } = useLoad(carregar, 30000);
  const [sel, setSel] = useState(null);
  const lista = data || [];
  return (
    <div data-testid="varreduras-page">
      <PageHeader title="Histórico de varreduras" subtitle="Cada execução do agendador ou manual. Clique em uma linha para ver o texto enviado." />
      <div className="lm-card overflow-x-auto">
        {lista.length === 0 ? <Empty testId="varreduras-vazio">Nenhuma varredura executada ainda.</Empty> : (
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Data</TableHead><TableHead>Disparo</TableHead><TableHead>Status</TableHead>
                <TableHead className="text-right">Críticos</TableHead><TableHead className="text-right">Novos</TableHead><TableHead className="text-right">Avanços</TableHead>
                <TableHead>Texto</TableHead><TableHead>Envio</TableHead><TableHead className="text-right">Duração</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {lista.map((v) => (
                <TableRow key={v.id} className="cursor-pointer" onClick={() => setSel(v)} data-testid={`varredura-row-${v.id}`}>
                  <TableCell className="whitespace-nowrap">{fmtData(v.iniciadaEm)}</TableCell>
                  <TableCell>{v.gatilho === "cron" ? "Cron" : "Manual"}</TableCell>
                  <TableCell>{STATUS[v.status] || v.status}</TableCell>
                  <TableCell className="text-right">{v.totais?.criticos ?? "—"}</TableCell>
                  <TableCell className="text-right">{v.totais?.novos ?? "—"}</TableCell>
                  <TableCell className="text-right">{v.totais?.avancos ?? "—"}</TableCell>
                  <TableCell>{v.origemTexto ? <OrigemBadge v={v.origemTexto} /> : "—"}</TableCell>
                  <TableCell>{v.statusEnvio ? <EnvioBadge v={v.statusEnvio} /> : "—"}</TableCell>
                  <TableCell className="text-right whitespace-nowrap">{(v.duracaoMs / 1000).toFixed(1)} s</TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        )}
      </div>
      <Detalhe v={sel} onClose={() => setSel(null)} />
    </div>
  );
}
