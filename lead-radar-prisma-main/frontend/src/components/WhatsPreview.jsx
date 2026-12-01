const negrito = (linha, i) =>
  linha.split(/(\*[^*\n]+\*)/g).map((p, j) =>
    p.startsWith("*") && p.endsWith("*") && p.length > 2 ? <b key={`${i}-${j}`}>{p.slice(1, -1)}</b> : p
  );

export const WhatsPreview = ({ texto, testId = "whatsapp-preview" }) => (
  <div className="rounded-lg bg-[#efe7dd] p-4" data-testid={testId}>
    <div className="ml-auto max-w-[95%] rounded-lg rounded-tr-none bg-[#d9fdd3] px-3.5 py-2.5 text-[13.5px] leading-relaxed text-[#111b21] shadow-sm">
      {texto.split("\n").map((linha, i) => (
        <div key={i} className="min-h-[1em] whitespace-pre-wrap break-words">{negrito(linha, i)}</div>
      ))}
    </div>
  </div>
);
