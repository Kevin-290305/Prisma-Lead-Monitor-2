import { useState } from "react";
import { Plus, X } from "lucide-react";
import { Input } from "@/components/ui/input";
import { Switch } from "@/components/ui/switch";

export const Secao = ({ icon: Icon, titulo, descricao, children, testId }) => (
  <section className="lm-card p-6 lm-fade" data-testid={testId}>
    <div className="mb-5 flex items-start gap-3">
      <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-indigo-50 text-indigo-600"><Icon className="h-4 w-4" /></span>
      <div>
        <h2 className="text-base font-semibold">{titulo}</h2>
        {descricao && <p className="mt-0.5 text-sm text-muted-foreground">{descricao}</p>}
      </div>
    </div>
    <div className="space-y-5">{children}</div>
  </section>
);

export const Linha = ({ label, ajuda, children }) => (
  <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between sm:gap-6">
    <div className="min-w-0">
      <div className="text-sm font-medium">{label}</div>
      {ajuda && <div className="text-xs text-muted-foreground">{ajuda}</div>}
    </div>
    <div className="shrink-0">{children}</div>
  </div>
);

export const Numero = ({ value, onChange, min, max, sufixo, testId }) => (
  <div className="flex items-center gap-2">
    <Input type="number" min={min} max={max} value={value} data-testid={testId}
      onChange={(e) => onChange(e.target.value === "" ? "" : Number(e.target.value))} className="w-28 text-right" />
    {sufixo && <span className="w-12 text-xs text-muted-foreground">{sufixo}</span>}
  </div>
);

export const Chave = ({ checked, onChange, testId }) => (
  <Switch checked={checked} onCheckedChange={onChange} data-testid={testId} />
);

export const Opcoes = ({ opcoes, value, onChange, testId }) => (
  <div className="flex flex-wrap gap-1.5 rounded-full border p-1" data-testid={testId}>
    {opcoes.map(([v, rot]) => (
      <button key={v} type="button" onClick={() => onChange(v)} data-testid={`${testId}-${v}`}
        className={`rounded-full px-3 py-1.5 text-xs transition-colors ${value === v ? "pl-gradient" : "text-muted-foreground hover:text-foreground"}`}>{rot}</button>
    ))}
  </div>
);

export const Lista = ({ itens, onChange, placeholder, testId }) => {
  const [novo, setNovo] = useState("");
  const add = () => {
    if (!novo.trim()) return;
    onChange([...itens, novo.trim()]);
    setNovo("");
  };
  return (
    <div className="w-full space-y-2 sm:w-80" data-testid={testId}>
      <div className="flex flex-wrap gap-1.5">
        {itens.map((it, i) => (
          <span key={`${it}-${i}`} className="flex items-center gap-1 rounded-full bg-secondary px-3 py-1 text-xs">
            {it}
            <button type="button" onClick={() => onChange(itens.filter((_, j) => j !== i))} data-testid={`${testId}-remover-${i}`} aria-label="Remover">
              <X className="h-3 w-3 text-muted-foreground hover:text-foreground" />
            </button>
          </span>
        ))}
      </div>
      <div className="flex gap-2">
        <Input value={novo} onChange={(e) => setNovo(e.target.value)} placeholder={placeholder} data-testid={`${testId}-input`}
          onKeyDown={(e) => { if (e.key === "Enter") { e.preventDefault(); add(); } }} />
        <button type="button" onClick={add} data-testid={`${testId}-add`}
          className="flex h-9 w-9 shrink-0 items-center justify-center rounded-md border hover:bg-secondary"><Plus className="h-4 w-4" /></button>
      </div>
    </div>
  );
};
