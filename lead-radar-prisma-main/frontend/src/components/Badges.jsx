const base = "inline-flex items-center rounded-full px-2 py-0.5 text-xs font-medium";

const ORIGEM = {
  ia: ["IA", "bg-violet-50 text-violet-700"],
  template: ["Template", "bg-amber-50 text-amber-800"],
  padrao: ["Mensagem padrão", "bg-slate-100 text-slate-700"],
};
const ENVIO = {
  enviado: ["Enviado", "bg-emerald-50 text-emerald-700"],
  parcial: ["Parcial", "bg-amber-50 text-amber-800"],
  falhou: ["Falhou", "bg-red-50 text-red-700"],
  nao_configurado: ["WhatsApp não configurado", "bg-slate-100 text-slate-600"],
};
const RESULTADO = {
  criado: "bg-emerald-50 text-emerald-700",
  atualizado: "bg-sky-50 text-sky-700",
  removido: "bg-slate-100 text-slate-700",
  ja_existia: "bg-slate-100 text-slate-700",
  ignorado: "bg-amber-50 text-amber-800",
  erro: "bg-red-50 text-red-700",
};

export const OrigemBadge = ({ v }) => {
  const [t, c] = ORIGEM[v] || [v, "bg-slate-100"];
  return <span className={`${base} ${c}`} data-testid="origem-badge">{t}</span>;
};

export const EnvioBadge = ({ v }) => {
  const [t, c] = ENVIO[v] || [v || "—", "bg-slate-100 text-slate-600"];
  return <span className={`${base} ${c}`} data-testid="envio-badge">{t}</span>;
};

export const ResultadoBadge = ({ v }) => (
  <span className={`${base} ${RESULTADO[v] || "bg-slate-100"}`} data-testid="resultado-badge">{v}</span>
);

export const SimNao = ({ ok, sim = "Configurada", nao = "Não configurada" }) => (
  <span className={`${base} ${ok ? "bg-emerald-50 text-emerald-700" : "bg-red-50 text-red-700"}`}>{ok ? sim : nao}</span>
);
