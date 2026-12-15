import { Navigate, Route, Routes } from "react-router-dom";

import { PaginaAccesos } from "./features/accesos/PaginaAccesos";
import { PaginaPublica } from "./features/accesos/PaginaPublica";
import { PaginaVerificacion } from "./features/accesos/PaginaVerificacion";
import { PaginaCursos } from "./features/academico/PaginaCursos";
import { PaginaEstudiantes } from "./features/academico/PaginaEstudiantes";
import { PaginaApoderados } from "./features/academico/PaginaApoderados";
import { PaginaEstandares } from "./features/pme/PaginaEstandares";
import { PaginaAcciones } from "./features/pme/PaginaAcciones";
import { PaginaPlanes } from "./features/pme/PaginaPlanes";
import { PaginaTalleres } from "./features/talleres/PaginaTalleres";
import { PaginaInstrumentos } from "./features/talleres/PaginaInstrumentos";
import { PaginaEvaluaciones } from "./features/talleres/PaginaEvaluaciones";
import { PaginaImportaciones } from "./features/ingesta/PaginaImportaciones";
import { PaginaDia } from "./features/dia/PaginaDia";
import { PaginaComparativas } from "./features/comparativas/PaginaComparativas";
import { PaginaReglasAlerta } from "./features/alertas/PaginaReglasAlerta";
import { PaginaAlertas } from "./features/alertas/PaginaAlertas";
import { PaginaPsicosocial } from "./features/psicosocial/PaginaPsicosocial";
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
      {/* Público: quien firma no tiene cuenta ni sesión. */}
      <Route path="/p/:token" element={<PaginaPublica />} />
      <Route path="/v/:evidenciaId" element={<PaginaVerificacion />} />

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
          <Route path="accesos" element={<PaginaAccesos />} />
          <Route path="cursos" element={<PaginaCursos />} />
          <Route path="estudiantes" element={<PaginaEstudiantes />} />
          <Route path="apoderados" element={<PaginaApoderados />} />
          <Route path="pme" element={<PaginaEstandares />} />
          <Route path="acciones" element={<PaginaAcciones />} />
          <Route path="planes" element={<PaginaPlanes />} />
          <Route path="talleres" element={<PaginaTalleres />} />
          <Route path="instrumentos" element={<PaginaInstrumentos />} />
          <Route path="evaluaciones" element={<PaginaEvaluaciones />} />
          <Route path="importaciones" element={<PaginaImportaciones />} />
          <Route path="dia" element={<PaginaDia />} />
          <Route path="comparativas" element={<PaginaComparativas />} />
          <Route path="alertas" element={<PaginaAlertas />} />
          <Route path="reglas-alerta" element={<PaginaReglasAlerta />} />
          <Route path="psicosocial" element={<PaginaPsicosocial />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Route>
      </Route>
    </Routes>
  );
}
