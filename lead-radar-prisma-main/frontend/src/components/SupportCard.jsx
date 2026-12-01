import { useState } from "react";
import { LifeBuoy, Mail, MessageCircle, ChevronUp } from "lucide-react";

const EMAIL = "prismadevelopmenttech@gmail.com";
const WHATS = "11966401785";
const WHATS_FMT = "(11) 96640-1785";

const Contato = ({ href, icon: Icon, titulo, valor, tone, testId }) => (
  <a href={href} target="_blank" rel="noreferrer" data-testid={testId} title={valor}
    className="group flex items-center gap-2.5 rounded-lg px-2.5 py-2 transition-colors hover:bg-white/[0.07]">
    <span className={`flex h-7 w-7 shrink-0 items-center justify-center rounded-md ${tone} transition-transform group-hover:scale-110`}>
      <Icon className="h-3.5 w-3.5" />
    </span>
    <span className="min-w-0">
      <span className="block text-[10px] uppercase tracking-[0.12em] text-[#7d8aae]">{titulo}</span>
      <span className="block truncate text-xs text-white">{valor}</span>
    </span>
  </a>
);

export const SupportCard = () => {
  const [aberto, setAberto] = useState(false);
  return (
    <div className="relative mx-3 mb-2 overflow-hidden rounded-xl border border-white/10 bg-white/[0.04]" data-testid="support-card">
      <div className="pointer-events-none absolute -right-8 -top-8 h-20 w-20 rounded-full bg-[#7b2ff7]/25 blur-2xl" />
      <button type="button" onClick={() => setAberto((v) => !v)} data-testid="support-toggle-btn"
        className="relative flex w-full items-center gap-3 px-3 py-2.5 text-left">
        <span className="flex h-8 w-8 items-center justify-center rounded-lg pl-gradient"><LifeBuoy className="h-4 w-4" /></span>
        <span className="flex-1">
          <span className="block text-sm font-medium text-white">Contate o suporte</span>
          <span className="block text-[11px] text-[#7d8aae]">Prisma IT</span>
        </span>
        <ChevronUp className={`h-4 w-4 text-[#9aa6c8] transition-transform duration-300 ${aberto ? "" : "rotate-180"}`} />
      </button>
      <div className={`grid transition-[grid-template-rows] duration-300 ease-out ${aberto ? "grid-rows-[1fr]" : "grid-rows-[0fr]"}`}>
        <div className="overflow-hidden">
          <div className="space-y-0.5 px-1.5 pb-2">
            <Contato href={`mailto:${EMAIL}`} icon={Mail} titulo="E-mail" valor={EMAIL} tone="bg-[#0a9dff]/20 text-[#6fc0ff]" testId="support-email-link" />
            <Contato href={`https://wa.me/55${WHATS}`} icon={MessageCircle} titulo="WhatsApp" valor={WHATS_FMT} tone="bg-emerald-500/20 text-emerald-300" testId="support-whatsapp-link" />
          </div>
        </div>
      </div>
    </div>
  );
};
