import { useState } from "react";
import { NavLink, Outlet, useNavigate } from "react-router-dom";
import { LayoutDashboard, History, Wand2, Settings, BookOpen, LogOut, Menu } from "lucide-react";
import { PrismaLogo } from "@/lib/brand";
import { Sheet, SheetContent, SheetTrigger, SheetTitle } from "@/components/ui/sheet";
import { Button } from "@/components/ui/button";
import { clearToken } from "@/lib/api";
import { RunScanDialog } from "@/components/RunScanDialog";
import { SupportCard } from "@/components/SupportCard";

const NAV = [
  { to: "/", label: "Dashboard", icon: LayoutDashboard, id: "dashboard" },
  { to: "/varreduras", label: "Histórico de varreduras", icon: History, id: "varreduras" },
  { to: "/assistente", label: "Assistente de configuração", icon: Wand2, id: "assistente" },
  { to: "/configuracoes", label: "Configurações", icon: Settings, id: "configuracoes" },
  { to: "/guia", label: "Guia de Ensino do Sistema", icon: BookOpen, id: "guia" },
];

const NavItems = ({ onNavigate }) => (
  <nav className="flex flex-col gap-1 px-3">
    {NAV.map(({ to, label, icon: Icon, id }) => (
      <NavLink key={to} to={to} end={to === "/"} onClick={onNavigate} data-testid={`nav-${id}`}
        className={({ isActive }) =>
          `flex items-center gap-3 rounded-md px-3 py-2.5 text-sm transition-colors ${
            isActive ? "bg-gradient-to-r from-[#0a9dff]/25 to-[#7b2ff7]/25 text-white shadow-[inset_2px_0_0_#4da3ff]" : "text-[#9aa6c8] hover:bg-white/5 hover:text-white"}`}>
        <Icon className="h-4 w-4 shrink-0" strokeWidth={1.75} />
        <span>{label}</span>
      </NavLink>
    ))}
  </nav>
);

const Brand = () => (
  <div className="flex items-center gap-2.5 px-6 py-6">
    <PrismaLogo className="h-9 w-9" testId="sidebar-logo" />
    <div className="leading-tight">
      <div className="text-sm font-semibold text-white">Prisma Lead Monitor</div>
    </div>
  </div>
);

export default function Layout() {
  const navigate = useNavigate();
  const [open, setOpen] = useState(false);
  const sair = () => { clearToken(); navigate("/login"); };
  return (
    <div className="min-h-screen md:pl-64">
      <aside className="fixed inset-y-0 left-0 hidden w-64 flex-col border-r border-white/5 pl-sidebar md:flex" data-testid="sidebar">
        <Brand />
        <NavItems />
        <div className="mt-auto"><SupportCard /></div>
        <button onClick={sair} data-testid="logout-btn"
          className="mx-3 mb-5 flex items-center gap-3 rounded-md px-3 py-2.5 text-sm text-[#9aa6c8] hover:bg-white/5 hover:text-white">
          <LogOut className="h-4 w-4" /> Sair
        </button>
      </aside>
      <header className="sticky top-0 z-20 flex h-16 items-center gap-3 border-b bg-white/85 px-4 backdrop-blur-md md:px-8">
        <Sheet open={open} onOpenChange={setOpen}>
          <SheetTrigger asChild>
            <Button variant="ghost" size="icon" className="md:hidden" data-testid="mobile-menu-btn"><Menu className="h-5 w-5" /></Button>
          </SheetTrigger>
          <SheetContent side="left" className="w-72 border-0 pl-sidebar p-0">
            <SheetTitle className="sr-only">Menu</SheetTitle>
            <Brand />
            <NavItems onNavigate={() => setOpen(false)} />
            <div className="mt-6"><SupportCard /></div>
            <button onClick={sair} className="mx-3 mt-2 flex items-center gap-3 px-3 py-2.5 text-sm text-[#9aa3b2]">
              <LogOut className="h-4 w-4" /> Sair
            </button>
          </SheetContent>
        </Sheet>
        <div className="flex-1" />
        <RunScanDialog />
      </header>
      <main className="mx-auto max-w-[1400px] px-4 py-8 md:px-8">
        <Outlet />
      </main>
    </div>
  );
}
