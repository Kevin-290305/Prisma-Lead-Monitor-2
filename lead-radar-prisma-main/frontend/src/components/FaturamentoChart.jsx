import { useState } from "react";
import { DollarSign, CalendarDays } from "lucide-react";
import { format } from "date-fns";
import { ptBR } from "date-fns/locale";
import { Area, AreaChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { api } from "@/lib/api";
import { useLoad } from "@/hooks/useLoad";
import { Popover, PopoverContent, PopoverTrigger } from "@/components/ui/popover";
import { Calendar } from "@/components/ui/calendar";
import { Button } from "@/components/ui/button";

const brl = (v) => (v || 0).toLocaleString("pt-BR", { style: "currency", currency: "BRL" });
const brlCurto = (v) => (v >= 1000 ? `R$ ${(v / 1000).toLocaleString("pt-BR", { maximumFractionDigits: 1 })}k` : `R$ ${v.toLocaleString("pt-BR", { maximumFractionDigits: 0 })}`);
const diaMes = (d) => `${d.slice(8, 10)}/${d.slice(5, 7)}`;
const PERIODOS = [7, 30, 90];

const Mini = ({ label, valor, testId }) => (
  <div>
    <div className="lm-label">{label}</div>
    <div className="mt-1 text-xl font-semibold tracking-tight" data-testid={testId}>{valor}</div>
  </div>
);

const Dica = ({ active, payload, label }) =>
  active && payload?.length ? (
    <div className="rounded-lg border bg-white px-3 py-2 text-xs shadow-md">
      <div className="font-medium">{diaMes(label)}</div>
      <div>{brl(payload[0].value)} · {payload[0].payload.ganhos} ganho(s)</div>
    </div>
  ) : null;

const iso = (d) => format(d, "yyyy-MM-dd");
const br = (d) => format(d, "dd/MM/yyyy");

const SeletorDatas = ({ periodo, onAplicar }) => {
  const [open, setOpen] = useState(false);
  const [sel, setSel] = useState(periodo);
  const ativo = !!periodo;
  const rotulo = ativo ? (periodo.to && iso(periodo.to) !== iso(periodo.from) ? `${br(periodo.from)} – ${br(periodo.to)}` : br(periodo.from)) : "Escolher datas";
  return (
    <Popover open={open} onOpenChange={(o) => { setOpen(o); if (o) setSel(periodo); }}>
      <PopoverTrigger asChild>
        <button data-testid="faturamento-datas-btn"
          className={`flex items-center gap-1.5 rounded-full border px-3 py-1.5 text-xs transition-colors ${ativo ? "pl-gradient border-transparent" : "text-muted-foreground hover:text-foreground"}`}>
          <CalendarDays className="h-3.5 w-3.5" /> {rotulo}
        </button>
      </PopoverTrigger>
      <PopoverContent align="end" className="w-auto p-0" data-testid="faturamento-calendario">
        <Calendar mode="range" numberOfMonths={2} locale={ptBR} selected={sel} onSelect={setSel}
          defaultMonth={sel?.from || new Date(new Date().getFullYear(), new Date().getMonth() - 1, 1)} disabled={{ after: new Date() }} />
        <div className="flex items-center justify-between gap-3 border-t p-3">
          <span className="text-xs text-muted-foreground">
            {sel?.from ? (sel.to ? `${br(sel.from)} até ${br(sel.to)}` : `Dia ${br(sel.from)} (clique outra data para um período)`) : "Clique em um dia ou em duas datas"}
          </span>
          <Button size="sm" disabled={!sel?.from} className="pl-gradient border-0" data-testid="faturamento-aplicar-btn"
            onClick={() => { onAplicar(sel); setOpen(false); }}>Aplicar</Button>
        </div>
      </PopoverContent>
    </Popover>
  );
};

export const FaturamentoChart = () => {
  const [dias, setDias] = useState(30);
  const [periodo, setPeriodo] = useState(null);
  const query = periodo ? `inicio=${iso(periodo.from)}&fim=${iso(periodo.to || periodo.from)}` : `dias=${dias}`;
  const { data } = useLoad(async () => (await api.get(`/faturamento?${query}`)).data, 60000, query);
  return (
    <div className="lm-card p-5 lm-fade" data-testid="faturamento-card">
      <div className="mb-5 flex flex-wrap items-center gap-3">
        <span className="flex h-8 w-8 items-center justify-center rounded-md bg-indigo-50 text-indigo-600"><DollarSign className="h-4 w-4" /></span>
        <div className="mr-auto">
          <div className="text-sm font-semibold">Faturamento</div>
          <div className="text-xs text-muted-foreground">Soma do valor dos negócios ganhos por dia{data ? ` · ${diaMes(data.inicio)} a ${diaMes(data.fim)}` : ""}</div>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <div className="flex rounded-full border p-0.5">
            {PERIODOS.map((p) => (
              <button key={p} onClick={() => { setDias(p); setPeriodo(null); }} data-testid={`faturamento-periodo-${p}`}
                className={`rounded-full px-3 py-1 text-xs transition-colors ${!periodo && dias === p ? "pl-gradient" : "text-muted-foreground hover:text-foreground"}`}>{p} dias</button>
            ))}
          </div>
          <SeletorDatas periodo={periodo} onAplicar={setPeriodo} />
        </div>
      </div>
      <div className="mb-5 grid grid-cols-2 gap-4 md:grid-cols-4">
        <Mini label="Faturado" valor={brl(data?.totalFaturado)} testId="faturamento-total" />
        <Mini label="Negócios ganhos" valor={data?.negociosGanhos ?? 0} testId="faturamento-ganhos" />
        <Mini label="Ticket médio" valor={brl(data?.ticketMedio)} testId="faturamento-ticket" />
        <Mini label="Em negociação" valor={brl(data?.emNegociacao)} testId="faturamento-aberto" />
      </div>
      <ResponsiveContainer width="100%" height={240}>
        <AreaChart data={data?.serie || []} margin={{ left: 4, right: 8, top: 4 }}>
          <defs>
            <linearGradient id="fatStroke" x1="0" y1="0" x2="1" y2="0">
              <stop offset="0%" stopColor="#0a9dff" /><stop offset="100%" stopColor="#7b2ff7" />
            </linearGradient>
            <linearGradient id="fatFill" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor="#3d6bff" stopOpacity={0.3} /><stop offset="100%" stopColor="#7b2ff7" stopOpacity={0} />
            </linearGradient>
          </defs>
          <CartesianGrid vertical={false} stroke="#eef0f5" />
          <XAxis dataKey="data" tickFormatter={diaMes} tick={{ fontSize: 11 }} minTickGap={24} />
          <YAxis tickFormatter={brlCurto} tick={{ fontSize: 11 }} width={64} />
          <Tooltip content={<Dica />} />
          <Area type="monotone" dataKey="valor" stroke="url(#fatStroke)" strokeWidth={2.5} fill="url(#fatFill)" />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  );
};
