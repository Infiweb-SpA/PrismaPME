import { Navigate, Route, Routes } from "react-router-dom";

import { PaginaLogin } from "./features/auth/PaginaLogin";
import { RequiereSesion } from "./features/auth/RequiereSesion";
import { PaginaEstablecimientos } from "./features/nucleo/PaginaEstablecimientos";
import { ProveedorEstablecimiento } from "./features/nucleo/contextoEstablecimiento";
import { PaginaPanel } from "./features/panel/PaginaPanel";
import { PaginaUsuarios } from "./features/usuarios/PaginaUsuarios";
import { Layout } from "./shared/componentes/Layout";

export function App() {
  return (
    <Routes>
      <Route path="/login" element={<PaginaLogin />} />

      <Route element={<RequiereSesion />}>
        <Route
          element={
            <ProveedorEstablecimiento>
              <Layout />
            </ProveedorEstablecimiento>
          }
        >
          <Route index element={<PaginaPanel />} />
          <Route path="establecimientos" element={<PaginaEstablecimientos />} />
          <Route path="usuarios" element={<PaginaUsuarios />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Route>
      </Route>
    </Routes>
  );
}
