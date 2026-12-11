import { pedir } from "../../shared/api/cliente";

export type EstadoAnio = "PLANIFICACION" | "ACTIVO" | "CERRADO";

export type Establecimiento = {
  id: string;
  nombre: string;
  rut: string | null;
  activo: boolean;
  creado_en: string;
};

export type AnioEscolar = {
  id: string;
  nombre: string;
  estado: EstadoAnio;
  fecha_inicio: string | null;
  fecha_fin: string | null;
  creado_en: string;
};

const BASE = "/api/establecimientos";

function cuerpo(datos: unknown): RequestInit {
  return {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(datos),
  };
}

export function listarEstablecimientos(): Promise<Establecimiento[]> {
  return pedir<Establecimiento[]>(BASE);
}

export function crearEstablecimiento(datos: {
  nombre: string;
  rut?: string;
}): Promise<Establecimiento> {
  return pedir<Establecimiento>(BASE, cuerpo(datos));
}

export function listarAnios(establecimientoId: string): Promise<AnioEscolar[]> {
  return pedir<AnioEscolar[]>(`${BASE}/${establecimientoId}/anios`);
}

export function crearAnio(
  establecimientoId: string,
  datos: { nombre: string; fecha_inicio?: string | null; fecha_fin?: string | null },
): Promise<AnioEscolar> {
  return pedir<AnioEscolar>(`${BASE}/${establecimientoId}/anios`, cuerpo(datos));
}

export function activarAnio(
  establecimientoId: string,
  anioId: string,
): Promise<AnioEscolar> {
  return pedir<AnioEscolar>(
    `${BASE}/${establecimientoId}/anios/${anioId}/activar`,
    { method: "POST" },
  );
}

export function cerrarAnio(
  establecimientoId: string,
  anioId: string,
): Promise<AnioEscolar> {
  return pedir<AnioEscolar>(
    `${BASE}/${establecimientoId}/anios/${anioId}/cerrar`,
    { method: "POST" },
  );
}
