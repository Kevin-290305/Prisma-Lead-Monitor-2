import { useEffect, useRef, useState } from "react";
import { AlertTriangle, UserPlus, TrendingUp, MessageCircle, Sparkles } from "lucide-react";
import { PrismaLogo } from "@/lib/brand";

export const LoginBackdrop = () => {
  const ref = useRef(null);
  useEffect(() => {
    const mover = (e) => {
      if (!ref.current) return;
      ref.current.style.setProperty("--mx", `${e.clientX}px`);
      ref.current.style.setProperty("--my", `${e.clientY}px`);
    };
    window.addEventListener("pointermove", mover);
    return () => { window.removeEventListener("pointermove", mover); };
  }, []);
  return (
    <div ref={ref} className="pointer-events-none absolute inset-0" aria-hidden>
      <div className="pl-grid absolute inset-0 opacity-60" />
      <div className="pl-blob pl-blob-a" />
      <div className="pl-blob pl-blob-b" />
      <div className="pl-blob pl-blob-c" />
      <div className="pl-spot absolute inset-0" />
      <div className="pl-noise absolute inset-0" />
    </div>
  );
};

const FRASES = ["leads parados na primeira etapa.", "vendedores com atendimento atrasado.", "o gargalo do seu funil.", "novos leads a cada 30 minutos."];

const Rotativo = () => {
  const [i, setI] = useState(0);
  useEffect(() => {
    const t = setInterval(() => { setI((v) => (v + 1) % FRASES.length); }, 2800);
    return () => { clearInterval(t); };
  }, []);
  return (
    <span key={i} className="pl-rotate block bg-gradient-to-r from-[#33b1ff] via-[#6b7bff] to-[#a06bff] bg-clip-text text-transparent" data-testid="login-rotating-text">
      {FRASES[i]}
    </span>
  );
};

const CHIPS = [
  { icon: AlertTriangle, t: "Leads críticos", c: "text-[#ff8a7a]" },
  { icon: UserPlus, t: "Novos leads", c: "text-[#5fe3b0]" },
  { icon: TrendingUp, t: "Avanços no funil", c: "text-[#6fb6ff]" },
  { icon: MessageCircle, t: "Relatório no WhatsApp", c: "text-[#b18bff]" },
  { icon: Sparkles, t: "Insights com IA", c: "text-[#ffd36e]" },
];

export const LoginShowcase = () => {
  const [tilt, setTilt] = useState({ x: 0, y: 0 });
  const onMove = (e) => {
    const r = e.currentTarget.getBoundingClientRect();
    setTilt({ x: ((e.clientY - r.top) / r.height - 0.5) * -14, y: ((e.clientX - r.left) / r.width - 0.5) * 14 });
  };
  return (
    <div className="hidden lg:block">
      <div className="pl-fade-up flex items-center gap-3" style={{ animationDelay: "0.05s" }}>
        <span className="rounded-full border border-white/10 bg-white/5 px-3 py-1 text-xs tracking-wide text-[#9fb0d8]">
          <span className="mr-2 inline-block h-1.5 w-1.5 animate-pulse rounded-full bg-[#5fe3b0] align-middle" />Monitoramento em tempo real
        </span>
      </div>
      <div className="mt-10 flex items-center gap-8">
        <div className="relative h-36 w-36 shrink-0" onMouseMove={onMove} onMouseLeave={() => setTilt({ x: 0, y: 0 })} data-testid="login-logo">
          <div className="pl-glow absolute inset-0 rounded-full" />
          <div className="pl-float relative h-full w-full drop-shadow-[0_20px_40px_rgba(80,110,255,0.55)] transition-transform duration-200"
            style={{ transform: `perspective(600px) rotateX(${tilt.x}deg) rotateY(${tilt.y}deg)` }}>
            <PrismaLogo className="h-full w-full" />
          </div>
        </div>
        <div className="pl-fade-up" style={{ animationDelay: "0.15s" }}>
          <div className="text-sm font-medium uppercase tracking-[0.3em] text-[#7f8bb3]">Prisma</div>
          <div className="text-3xl font-semibold tracking-tight">Lead Monitor</div>
        </div>
      </div>
      <h1 className="pl-fade-up mt-12 max-w-xl text-4xl font-semibold leading-[1.15] tracking-tight xl:text-5xl" style={{ animationDelay: "0.25s" }}>
        Enxergue antes de todo mundo
        <Rotativo />
      </h1>
      <div className="mt-10 flex max-w-xl flex-wrap gap-3">
        {CHIPS.map(({ icon: Icon, t, c }, idx) => (
          <span key={t} className="pl-fade-up pl-chip flex items-center gap-2 rounded-xl border border-white/10 bg-white/[0.04] px-4 py-2.5 text-sm text-[#cdd5ee] backdrop-blur-md"
            style={{ animationDelay: `${0.35 + idx * 0.08}s` }}>
            <Icon className={`h-4 w-4 ${c}`} /> {t}
          </span>
        ))}
      </div>
    </div>
  );
};
