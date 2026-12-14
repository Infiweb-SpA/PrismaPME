import { pedir } from "../../shared/api/cliente";

export type TipoAcceso = "SALIDA" | "REUNION" | "ENTREVISTA";

export type MetodoFirma = "PANTALLA" | "ENLACE";

export type Sesion = {
  id: string;
  tipo: TipoAcceso;
  titulo: string;
  expira_en: string;
  cerrada_en: string | null;
  creado_en: string;
};

export type AccesoCreado = Sesion & { token: string };

export type Evidencia = {
  id: string;
  hash_sha256: string;
  metodo: MetodoFirma;
  firmado_en: string;
  ip: string | null;
  dispositivo: string;
  integra: boolean;
};

export type Registro = {
  id: string;
  run: string;
  nombre: string;
  creado_en: string;
  evidencia: Evidencia | null;
};

export type Comprobante = Pick<
  Evidencia,
  "id" | "hash_sha256" | "metodo" | "firmado_en"
>;

export type EvidenciaPublica = Comprobante & {
  run: string;
  titulo: string;
  tipo: TipoAcceso;
  establecimiento: string;
  integra: boolean;
};

export type FirmaRegistrada = Omit<Registro, "evidencia"> & {
  evidencia: Comprobante;
};

export type Actividad = {
  titulo: string;
  tipo: TipoAcceso;
  establecimiento: string;
  expira_en: string;
  alcance_firma: string;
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

export function verificarEvidencia(
  establecimientoId: string,
  evidenciaId: string,
): Promise<Evidencia> {
  return pedir<Evidencia>(
    `/api/establecimientos/${establecimientoId}/evidencias/${evidenciaId}`,
  );
}

export function obtenerActividad(token: string): Promise<Actividad> {
  return pedir<Actividad>(`/api/publico/${token}`);
}

export function obtenerComprobante(evidenciaId: string): Promise<EvidenciaPublica> {
  return pedir<EvidenciaPublica>(`/api/publico/evidencias/${evidenciaId}`);
}

export function registrarFirma(
  token: string,
  datos: { run: string; nombre: string },
): Promise<FirmaRegistrada> {
  return pedir<FirmaRegistrada>(`/api/publico/${token}/registros`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(datos),
  });
}
