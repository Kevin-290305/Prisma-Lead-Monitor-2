import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { Loader2, Mail, Lock, Eye, EyeOff, ArrowRight } from "lucide-react";
import { api, errMsg, setToken } from "@/lib/api";
import { PrismaLogo } from "@/lib/brand";
import { LoginBackdrop, LoginShowcase } from "@/components/LoginVisuals";

const Campo = ({ icon: Icon, children }) => (
  <div className="group relative">
    <Icon className="pointer-events-none absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-[#7c86a8] transition-colors group-focus-within:text-[#4da3ff]" />
    {children}
  </div>
);

const inputCls = "h-12 w-full rounded-xl border border-white/10 bg-white/[0.04] pl-11 pr-11 text-[15px] text-white placeholder:text-[#5f6987] outline-none transition-[border-color,box-shadow,background-color] focus:border-[#4da3ff]/60 focus:bg-white/[0.07] focus:shadow-[0_0_0_4px_rgba(77,163,255,0.15)]";

export default function Login() {
  const navigate = useNavigate();
  const [usuario, setUsuario] = useState("");
  const [senha, setSenha] = useState("");
  const [ver, setVer] = useState(false);
  const [erro, setErro] = useState("");
  const [loading, setLoading] = useState(false);
  const [ok, setOk] = useState(false);
  const [shake, setShake] = useState(false);

  const entrar = async (e) => {
    e.preventDefault();
    setLoading(true);
    setErro("");
    try {
      const { data } = await api.post("/auth/login", { usuario, senha });
      setToken(data.token);
      setOk(true);
      setTimeout(() => navigate("/"), 650);
    } catch (err) {
      setErro(errMsg(err));
      setLoading(false);
      setShake(true);
      setTimeout(() => setShake(false), 500);
    }
  };

  return (
    <div className="relative min-h-screen overflow-hidden bg-[#060a18] text-white">
      <LoginBackdrop />
      <div className="relative z-10 mx-auto grid min-h-screen max-w-7xl items-center gap-12 px-6 py-10 lg:grid-cols-[1.15fr_1fr] lg:px-12">
        <LoginShowcase />
        <form onSubmit={entrar} data-testid="login-form"
          className={`pl-card-in mx-auto w-full max-w-md rounded-3xl border border-white/10 bg-white/[0.045] p-8 shadow-[0_30px_80px_-20px_rgba(10,20,60,0.8)] backdrop-blur-2xl sm:p-10 ${ok ? "pl-success" : ""} ${shake ? "pl-shake" : ""}`}>
          <div className="mb-8 flex items-center gap-3 lg:hidden">
            <PrismaLogo className="h-10 w-10" />
            <span className="text-lg font-semibold">Prisma Lead Monitor</span>
          </div>
          <h2 className="text-2xl font-semibold tracking-tight sm:text-3xl">Bem-vindo de volta</h2>
          <p className="mt-2 text-sm text-[#8d97b8]">Entre para acompanhar seu funil em tempo real.</p>
          <div className="mt-8 space-y-4">
            <Campo icon={Mail}>
              <input className={inputCls} placeholder="seu@email.com" value={usuario} onChange={(e) => setUsuario(e.target.value)}
                autoComplete="username" required data-testid="login-usuario-input" aria-label="E-mail" />
            </Campo>
            <Campo icon={Lock}>
              <input className={inputCls} type={ver ? "text" : "password"} placeholder="Sua senha" value={senha}
                onChange={(e) => setSenha(e.target.value)} autoComplete="current-password" required data-testid="login-senha-input" aria-label="Senha" />
              <button type="button" onClick={() => setVer((v) => !v)} data-testid="login-toggle-senha-btn" aria-label="Mostrar senha"
                className="absolute right-3 top-1/2 -translate-y-1/2 rounded-md p-1 text-[#7c86a8] transition-colors hover:text-white">
                {ver ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
              </button>
            </Campo>
          </div>
          {erro && <p className="mt-4 rounded-xl border border-red-400/20 bg-red-500/10 px-4 py-2.5 text-sm text-red-300" data-testid="login-error">{erro}</p>}
          <button type="submit" disabled={loading} data-testid="login-submit-btn"
            className="pl-btn group relative mt-7 flex h-12 w-full items-center justify-center gap-2 overflow-hidden rounded-xl bg-gradient-to-r from-[#0a9dff] via-[#3d6bff] to-[#7b2ff7] text-[15px] font-semibold shadow-[0_10px_30px_-8px_rgba(61,107,255,0.7)] transition-transform hover:-translate-y-0.5 active:translate-y-0 disabled:opacity-80">
            {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : null}
            {ok ? "Acesso liberado" : loading ? "Entrando..." : "Entrar no painel"}
            {!loading && <ArrowRight className="h-4 w-4 transition-transform group-hover:translate-x-1" />}
          </button>
          <p className="mt-6 text-center text-xs text-[#5f6987]">Acesso restrito à equipe de gestão.</p>
        </form>
      </div>
    </div>
  );
}
