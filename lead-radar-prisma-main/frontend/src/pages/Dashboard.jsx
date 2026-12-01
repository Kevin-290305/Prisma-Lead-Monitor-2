import { AlertTriangle, UserPlus, TrendingUp } from "lucide-react";
import { Bar, BarChart, ResponsiveContainer, Tooltip, XAxis, YAxis, CartesianGrid } from "recharts";
import { api, fmtData } from "@/lib/api";
import { useLoad } from "@/hooks/useLoad";
import { PageHeader, Empty } from "@/components/PageHeader";
import { WhatsPreview } from "@/components/WhatsPreview";
import { EnvioBadge, OrigemBadge } from "@/components/Badges";
import { Skeleton } from "@/components/ui/skeleton";
import { LeadsTable, AvancosTable } from "@/components/LeadTables";
import { FaturamentoChart } from "@/components/FaturamentoChart";
import { StatusBar } from "@/components/StatusBar";

const carregar = async () => (await api.get("/dashboard")).data;

const Kpi = ({ icon: Icon, label, value, hint, tone, testId }) => (
  <div className="lm-card relative overflow-hidden p-5 lm-fade transition-shadow hover:shadow-[0_12px_30px_-12px_rgba(61,107,255,0.35)]" data-testid={testId}>
    <div className="absolute inset-x-0 top-0 h-[3px] bg-gradient-to-r from-[#0a9dff] via-[#3d6bff] to-[#7b2ff7]" />
    <div className="flex items-center justify-between">
      <span className="lm-label">{label}</span>
      <span className={`flex h-8 w-8 items-center justify-center rounded-md ${tone}`}><Icon className="h-4 w-4" /></span>
    </div>
    <div className="mt-3 text-4xl font-semibold tracking-tight" data-testid={`${testId}-value`}>{value}</div>
    <div className="mt-1 text-xs text-muted-foreground">{hint}</div>
  </div>
);

const ChartVendedores = ({ dados }) => (
  <div className="lm-card p-5" data-testid="chart-criticos-vendedor">
    <div className="lm-label mb-4">Críticos por vendedor</div>
    {dados.length === 0 ? <Empty>Nenhum lead crítico.</Empty> : (
      <ResponsiveContainer width="100%" height={Math.max(180, dados.length * 38)}>
        <BarChart data={dados} layout="vertical" margin={{ left: 8, right: 16 }}>
          <CartesianGrid horizontal={false} stroke="#eef0f3" />
          <XAxis type="number" allowDecimals={false} tick={{ fontSize: 12 }} />
          <YAxis type="category" dataKey="vendedor" width={120} tick={{ fontSize: 12 }} />
          <Tooltip formatter={(v) => [v, "críticos"]} />
          <Bar dataKey="total" fill="#d1453b" radius={[0, 4, 4, 0]} barSize={18} />
        </BarChart>
      </ResponsiveContainer>
    )}
  </div>
);

const UltimoRelatorio = ({ v }) => (
  <div className="lm-card p-5" data-testid="ultimo-relatorio">
    <div className="mb-3 flex flex-wrap items-center gap-2">
      <span className="lm-label mr-auto">Último relatório</span>
      {v && <OrigemBadge v={v.origemTexto} />}
      {v && <EnvioBadge v={v.statusEnvio} />}
    </div>
    {v ? (
      <>
        <div className="mb-3 text-xs text-muted-foreground">{fmtData(v.iniciadaEm)} · {v.gatilho}</div>
        <WhatsPreview texto={v.mensagem} />
      </>
    ) : <Empty>Nenhum relatório gerado ainda.</Empty>}
  </div>
);

export default function Dashboard() {
  const { data, loading } = useLoad(carregar, 30000);
  if (loading || !data) return <div className="grid gap-4 md:grid-cols-3">{[1, 2, 3].map((i) => <Skeleton key={i} className="h-32" />)}</div>;
  const { criticos, novos, avancos } = data;
  return (
    <div data-testid="dashboard-page">
      <PageHeader title="Visão operacional" subtitle={`${data.totalLeads} leads monitorados · janela de ${data.janelaMinutos} min · atualiza a cada 30 s`} />
      <StatusBar data={data} />
      <div className="grid gap-4 md:grid-cols-3">
        <Kpi icon={AlertTriangle} label="Leads críticos agora" value={criticos.total} hint={`Na primeira etapa há ${data.limiteAtrasoMinutos} min ou mais`} tone="bg-red-50 text-red-600" testId="kpi-criticos" />
        <Kpi icon={UserPlus} label="Novos leads" value={novos.total} hint={`Entraram nos últimos ${data.janelaMinutos} min`} tone="bg-emerald-50 text-emerald-600" testId="kpi-novos" />
        <Kpi icon={TrendingUp} label="Avanços no funil" value={avancos.total} hint={`Saíram da primeira etapa nos últimos ${data.janelaMinutos} min`} tone="bg-indigo-50 text-indigo-600" testId="kpi-avancos" />
      </div>
      <div className="mt-6">
        <FaturamentoChart />
      </div>
      <div className="mt-6 grid gap-6 xl:grid-cols-[1.6fr_1fr]">
        <LeadsTable titulo="Leads críticos agora" bloco={criticos} testId="tabela-criticos" critico />
        <ChartVendedores dados={criticos.porVendedor} />
      </div>
      <div className="mt-6 grid gap-6 xl:grid-cols-[1.6fr_1fr]">
        <div className="space-y-6">
          <LeadsTable titulo="Novos leads" bloco={novos} testId="tabela-novos" />
          <AvancosTable leads={avancos.leads} />
        </div>
        <UltimoRelatorio v={data.ultimaVarredura} />
      </div>
    </div>
  );
}
