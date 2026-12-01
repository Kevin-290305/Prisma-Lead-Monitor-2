import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Timer, Briefcase, Radio, ChevronRight } from "lucide-react";

const DIAS = ["Dom", "Seg", "Ter", "Qua", "Qui", "Sex", "Sáb"];
const pad = (n) => String(n).padStart(2, "0");

const useAgora = () => {
  const [agora, setAgora] = useState(Date.now());
  useEffect(() => {
    const t = setInterval(() => { setAgora(Date.now()); }, 1000);
    return () => { clearInterval(t); };
  }, []);
  return agora;
};

const Pill = ({ icon: Icon, tone, label, children, onClick, testId, title }) => (
  <button type="button" onClick={onClick} title={title} data-testid={testId}
    className={`group relative flex min-w-[230px] flex-1 items-center gap-3 overflow-hidden rounded-2xl border bg-white px-4 py-3 text-left transition-[transform,box-shadow,border-color] duration-200 hover:-translate-y-0.5 hover:border-[#3d6bff]/40 hover:shadow-[0_12px_28px_-14px_rgba(61,107,255,0.55)] ${onClick ? "cursor-pointer" : "cursor-default"}`}>
    <span className={`flex h-10 w-10 shrink-0 items-center justify-center rounded-xl ${tone}`}><Icon className="h-[18px] w-[18px]" /></span>
    <span className="min-w-0 flex-1">
      <span className="block text-[10.5px] font-semibold uppercase tracking-[0.14em] text-muted-foreground">{label}</span>
      {children}
    </span>
    {onClick && <ChevronRight className="h-4 w-4 text-muted-foreground transition-transform group-hover:translate-x-0.5" />}
  </button>
);

const Contagem = ({ proxima, intervaloMin, ativo }) => {
  const agora = useAgora();
  if (!ativo || !proxima) return <span className="block text-sm font-medium">Automática desligada</span>;
  const alvo = new Date(proxima).getTime();
  const resta = Math.max(0, Math.floor((alvo - agora) / 1000));
  const pct = Math.min(100, Math.max(0, 100 - (resta / (intervaloMin * 60)) * 100));
  const hora = new Date(proxima).toLocaleTimeString("pt-BR", { hour: "2-digit", minute: "2-digit", timeZone: "America/Sao_Paulo" });
  return (
    <>
      <span className="flex items-baseline gap-2">
        <span className="font-mono text-lg font-semibold tabular-nums tracking-tight" data-testid="status-countdown">
          {resta >= 3600 ? `${Math.floor(resta / 3600)}:` : ""}{pad(Math.floor((resta % 3600) / 60))}:{pad(resta % 60)}
        </span>
        <span className="text-xs text-muted-foreground">às {hora}</span>
      </span>
      <span className="mt-1.5 block h-1 w-full overflow-hidden rounded-full bg-secondary">
        <span className="block h-full rounded-full transition-[width] duration-1000 ease-linear" style={{ width: `${pct}%`, backgroundImage: "linear-gradient(90deg,#0a9dff,#7b2ff7)" }} />
      </span>
    </>
  );
};

const Ponto = ({ on }) => (
  <span className="relative flex h-2.5 w-2.5">
    {on && <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-emerald-400 opacity-70" />}
    <span className={`relative inline-flex h-2.5 w-2.5 rounded-full ${on ? "bg-emerald-500" : "bg-amber-500"}`} />
  </span>
);

export const StatusBar = ({ data }) => {
  const navigate = useNavigate();
  const h = data.horario;
  const dias = h.dias.map((d) => DIAS[d]).join(" · ");
  const p = data.polling;
  return (
    <div className="mb-8 flex flex-wrap gap-3 lm-fade" data-testid="status-bar">
      <Pill icon={Timer} tone="bg-indigo-50 text-indigo-600" label="Próxima varredura" testId="status-proxima"
        title={`A cada ${data.intervaloMin} min`} onClick={() => navigate("/configuracoes")}>
        <Contagem proxima={data.proximaVarredura} intervaloMin={data.intervaloMin} ativo={data.cronAtivo} />
      </Pill>
      <Pill icon={Briefcase} tone={data.emHorarioComercial ? "bg-emerald-50 text-emerald-600" : "bg-amber-50 text-amber-600"}
        label="Expediente" testId="horario-comercial-status" title={dias} onClick={() => navigate("/configuracoes")}>
        <span className="flex items-center gap-2 text-sm font-medium">
          <Ponto on={data.emHorarioComercial} />
          {!h.ativo ? "Sem restrição de horário" : data.emHorarioComercial ? "Operando agora" : "Fora do expediente"}
        </span>
        <span className="mt-0.5 block font-mono text-xs text-muted-foreground">{h.inicio} – {h.fim} · {dias}</span>
      </Pill>
      <Pill icon={Radio} tone={p.ativo ? "bg-violet-50 text-violet-600" : "bg-slate-100 text-slate-500"} label="Polling (plano B)"
        testId="polling-status" onClick={() => navigate("/configuracoes")}>
        <span className="block text-sm font-medium">{p.ativo ? `Ativo · a cada ${p.intervaloMin} min` : "Desligado"}</span>
        <span className="mt-0.5 block text-xs text-muted-foreground">{p.ativo ? `${p.processados} processados na última` : "Webhook em uso"}</span>
      </Pill>
    </div>
  );
};
