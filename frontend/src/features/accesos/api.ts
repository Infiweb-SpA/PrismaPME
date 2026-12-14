import { pedir } from "../../shared/api/cliente";

export type TipoAcceso = "SALIDA" | "REUNION" | "ENTREVISTA";

export type Sesion = {
  id: string;
  tipo: TipoAcceso;
  titulo: string;
  expira_en: string;
  cerrada_en: string | null;
  creado_en: string;
};

export type AccesoCreado = Sesion & { token: string };

export type Registro = {
  id: string;
  run: string;
  nombre: string;
  creado_en: string;
};

export type Actividad = {
  titulo: string;
  tipo: TipoAcceso;
  establecimiento: string;
  expira_en: string;
};

export function crearAcceso(
  establecimientoId: string,
  datos: { tipo: TipoAcceso; titulo: string; minutos_vigencia: number },
): Promise<AccesoCreado> {
  return pedir<AccesoCreado>(
    `/api/establecimientos/${establecimientoId}/accesos`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(datos),
    },
  );
}

export function listarAccesos(establecimientoId: string): Promise<Sesion[]> {
  return pedir<Sesion[]>(`/api/establecimientos/${establecimientoId}/accesos`);
}

export function cerrarAcceso(
  establecimientoId: string,
  sesionId: string,
): Promise<Sesion> {
  return pedir<Sesion>(
    `/api/establecimientos/${establecimientoId}/accesos/${sesionId}/cerrar`,
    { method: "POST" },
  );
}

export function listarRegistros(
  establecimientoId: string,
  sesionId: string,
): Promise<Registro[]> {
  return pedir<Registro[]>(
    `/api/establecimientos/${establecimientoId}/accesos/${sesionId}/registros`,
  );
}

export function obtenerActividad(token: string): Promise<Actividad> {
  return pedir<Actividad>(`/api/publico/${token}`);
}

export function registrarFirma(
  token: string,
  datos: { run: string; nombre: string },
): Promise<Registro> {
  return pedir<Registro>(`/api/publico/${token}/registros`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(datos),
  });
}
