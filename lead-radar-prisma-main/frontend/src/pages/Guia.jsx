import { useState } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { Copy, Check, GraduationCap, Rocket } from "lucide-react";
import { api } from "@/lib/api";
import { useLoad } from "@/hooks/useLoad";

const carregar = async () => (await api.get("/guia")).data;

const CodeBlock = ({ children }) => {
  const [ok, setOk] = useState(false);
  const texto = String(children?.props?.children ?? "").replace(/\n$/, "");
  const copiar = async () => {
    try {
      await navigator.clipboard.writeText(texto);
      setOk(true);
      setTimeout(() => setOk(false), 1500);
    } catch {
      setOk(false);
    }
  };
  return (
    <div className="group relative my-4">
      <button onClick={copiar} data-testid="guia-copy-btn"
        className="absolute right-2 top-2 flex items-center gap-1 rounded bg-white/10 px-2 py-1 text-xs text-white hover:bg-white/20">
        {ok ? <Check className="h-3.5 w-3.5" /> : <Copy className="h-3.5 w-3.5" />} {ok ? "Copiado" : "Copiar"}
      </button>
      <pre className="overflow-x-auto rounded-md bg-[#0b1022] p-4 pr-24 text-[12.5px] leading-relaxed text-[#d6dbe3]">{texto}</pre>
    </div>
  );
};

const ABAS = [
  { id: "ensino", label: "Como usar o sistema", icon: GraduationCap },
  { id: "markdown", label: "Implantação no DataCrazy", icon: Rocket },
];

export default function Guia() {
  const { data } = useLoad(carregar);
  const [aba, setAba] = useState("ensino");
  if (!data) return null;
  return (
    <div className="mx-auto max-w-3xl" data-testid="guia-page">
      <div className="mb-8 inline-flex rounded-full border bg-white p-1 shadow-sm">
        {ABAS.map(({ id, label, icon: Icon }) => (
          <button key={id} onClick={() => setAba(id)} data-testid={`guia-aba-${id}`}
            className={`flex items-center gap-2 rounded-full px-4 py-2 text-sm transition-colors ${aba === id ? "pl-gradient" : "text-muted-foreground hover:text-foreground"}`}>
            <Icon className="h-4 w-4" /> {label}
          </button>
        ))}
      </div>
      <div className="lm-md lm-fade" key={aba}>
        <ReactMarkdown remarkPlugins={[remarkGfm]} components={{ pre: CodeBlock }}>{data[aba]}</ReactMarkdown>
      </div>
    </div>
  );
}
