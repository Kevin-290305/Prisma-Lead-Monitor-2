import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { Empty } from "@/components/PageHeader";

const tempoTone = (min) =>
  min >= 120 ? "bg-red-50 text-red-700" : min >= 30 ? "bg-amber-50 text-amber-800" : "bg-slate-100 text-slate-700";

const Card = ({ titulo, extra, testId, children }) => (
  <div className="lm-card overflow-hidden" data-testid={testId}>
    <div className="flex items-center justify-between border-b px-5 py-3.5">
      <span className="text-sm font-semibold">{titulo}</span>
      {extra && <span className="text-xs text-muted-foreground">{extra}</span>}
    </div>
    <div className="max-h-[440px] overflow-auto">{children}</div>
  </div>
);

export const LeadsTable = ({ titulo, bloco, testId, critico }) => (
  <Card titulo={`${titulo} (${bloco.total})`} testId={testId}
    extra={bloco.omitidos ? `mostrando ${bloco.leads.length} mais antigos · +${bloco.omitidos} omitidos` : null}>
    {bloco.leads.length === 0 ? <Empty>{critico ? "Nenhum lead parado na primeira etapa." : "Nenhum lead novo na janela."}</Empty> : (
      <Table>
        <TableHeader>
          <TableRow><TableHead>Nome</TableHead><TableHead>Telefone</TableHead><TableHead>{critico ? "Parado há" : "Entrou há"}</TableHead><TableHead>Vendedor</TableHead></TableRow>
        </TableHeader>
        <TableBody>
          {bloco.leads.map((l) => (
            <TableRow key={l.id} data-testid={`${testId}-row-${l.id}`}>
              <TableCell className="font-medium">{l.nome}</TableCell>
              <TableCell className="whitespace-nowrap text-muted-foreground">{l.telefone}</TableCell>
              <TableCell><span className={`rounded-full px-2 py-0.5 text-xs font-medium ${critico ? tempoTone(l.minutosParado) : "bg-emerald-50 text-emerald-700"}`}>{l.tempoFmt}</span></TableCell>
              <TableCell>{l.vendedor}</TableCell>
            </TableRow>
          ))}
        </TableBody>
      </Table>
    )}
  </Card>
);

export const AvancosTable = ({ leads }) => (
  <Card titulo={`Avanços no funil (${leads.length})`} testId="tabela-avancos">
    {leads.length === 0 ? <Empty>Nenhum avanço na janela.</Empty> : (
      <Table>
        <TableHeader>
          <TableRow><TableHead>Nome</TableHead><TableHead>De → Para</TableHead><TableHead>Há</TableHead><TableHead>Vendedor</TableHead></TableRow>
        </TableHeader>
        <TableBody>
          {leads.map((l) => (
            <TableRow key={l.id} data-testid={`tabela-avancos-row-${l.id}`}>
              <TableCell className="font-medium">{l.nome}</TableCell>
              <TableCell className="text-muted-foreground">{l.de || "—"} → <span className="text-foreground">{l.para || (l.status === "won" ? "Ganho" : "—")}</span></TableCell>
              <TableCell className="whitespace-nowrap">{l.ha}</TableCell>
              <TableCell>{l.vendedor}</TableCell>
            </TableRow>
          ))}
        </TableBody>
      </Table>
    )}
  </Card>
);
