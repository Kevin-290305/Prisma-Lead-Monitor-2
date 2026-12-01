import "@/App.css";
import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import { Toaster } from "@/components/ui/sonner";
import { getToken } from "@/lib/api";
import Layout from "@/components/Layout";
import Login from "@/pages/Login";
import Dashboard from "@/pages/Dashboard";
import Varreduras from "@/pages/Varreduras";
import Assistente from "@/pages/Assistente";
import Configuracoes from "@/pages/Configuracoes";
import Guia from "@/pages/Guia";

const Protegido = ({ children }) => (getToken() ? children : <Navigate to="/login" replace />);

function App() {
  return (
    <BrowserRouter>
      <Toaster richColors position="top-right" />
      <Routes>
        <Route path="/login" element={<Login />} />
        <Route element={<Protegido><Layout /></Protegido>}>
          <Route path="/" element={<Dashboard />} />
          <Route path="/varreduras" element={<Varreduras />} />
          <Route path="/assistente" element={<Assistente />} />
          <Route path="/configuracoes" element={<Configuracoes />} />
          <Route path="/guia" element={<Guia />} />
        </Route>
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </BrowserRouter>
  );
}

export default App;
