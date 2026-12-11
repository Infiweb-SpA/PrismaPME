import { Navigate, Route, Routes } from "react-router-dom";

import { PaginaLogin } from "./features/auth/PaginaLogin";
import { RequiereSesion } from "./features/auth/RequiereSesion";
import { PaginaEstablecimientos } from "./features/nucleo/PaginaEstablecimientos";
import { PaginaPanel } from "./features/panel/PaginaPanel";
import { Layout } from "./shared/componentes/Layout";

export function App() {
  return (
    <Routes>
      <Route path="/login" element={<PaginaLogin />} />

      <Route element={<RequiereSesion />}>
        <Route element={<Layout />}>
          <Route index element={<PaginaPanel />} />
          <Route path="establecimientos" element={<PaginaEstablecimientos />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Route>
      </Route>
    </Routes>
  );
}
