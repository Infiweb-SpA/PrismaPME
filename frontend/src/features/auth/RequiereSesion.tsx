import { Navigate, Outlet, useLocation } from "react-router-dom";

import { useSesion } from "./contexto";

/** Guarda de rutas: sin sesión no se renderiza nada, se redirige a /login. */
export function RequiereSesion() {
  const { usuario } = useSesion();
  const ubicacion = useLocation();

  if (!usuario) {
    return <Navigate to="/login" replace state={{ desde: ubicacion.pathname }} />;
  }

  return <Outlet />;
}
