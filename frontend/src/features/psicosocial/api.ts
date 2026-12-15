import { pedir } from "../../shared/api/cliente";

export type EstadoDerivacion = "PENDIENTE" | "EN_SEGUIMIENTO" | "CERRADA";

export const ESTADOS_DERIVACION: {
  valor: EstadoDerivacion;
  etiqueta: string;
}[] = [
  { valor: "PENDIENTE", etiqueta: "Pendiente" },
  { valor: "EN_SEGUIMIENTO", etiqueta: "En seguimiento" },
  { valor: "CERRADA", etiqueta: "Cerrada" },
];

export type DerivacionResumen = {
  id: string;
  anio_escolar_id: string;
  estudiante_id: string;
  run: string;
  nombres: string;
  apellidos: string;
  curso_id: string;
  curso: string;
  estado: EstadoDerivacion;
  creado_en: string;
  actualizado_en: string;
};

export type FichaPsicosocial = {
  id: string;
  antecedentes: string;
  observaciones: string;
  plan_intervencion: string;
  creado_en: string;
  actualizado_en: string;
};

export type SeguimientoPsicosocial = {
  id: string;
  fecha: string;
  descripcion: string;
  creado_en: string;
};

export type DerivacionDetalle = DerivacionResumen & {
  motivo: string;
  ficha: FichaPsicosocial | null;
  seguimientos: SeguimientoPsicosocial[];
};

const BASE = "/api/establecimientos";

export function listarDerivaciones(
  establecimientoId: string,
  anioEscolarId: string,
  filtros?: { estado?: EstadoDerivacion; estudianteId?: string },
): Promise<DerivacionResumen[]> {
  const parametros = new URLSearchParams({ anio_escolar_id: anioEscolarId });
  if (filtros?.estado) parametros.set("estado", filtros.estado);
  if (filtros?.estudianteId) {
    parametros.set("estudiante_id", filtros.estudianteId);
  }
  return pedir<DerivacionResumen[]>(
    `${BASE}/${establecimientoId}/derivaciones-psicosociales?${parametros.toString()}`,
  );
}

export function crearDerivacion(
  establecimientoId: string,
  datos: { anio_escolar_id: string; estudiante_id: string; motivo: string },
): Promise<DerivacionResumen> {
  return pedir<DerivacionResumen>(
    `${BASE}/${establecimientoId}/derivaciones-psicosociales`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(datos),
    },
  );
}

export function obtenerDerivacion(
  establecimientoId: string,
  derivacionId: string,
): Promise<DerivacionDetalle> {
  return pedir<DerivacionDetalle>(
    `${BASE}/${establecimientoId}/derivaciones-psicosociales/${derivacionId}`,
  );
}

export function actualizarEstadoDerivacion(
  establecimientoId: string,
  derivacionId: string,
  estado: EstadoDerivacion,
): Promise<DerivacionResumen> {
  return pedir<DerivacionResumen>(
    `${BASE}/${establecimientoId}/derivaciones-psicosociales/${derivacionId}`,
    {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ estado }),
    },
  );
}

export function guardarFichaPsicosocial(
  establecimientoId: string,
  derivacionId: string,
  datos: {
    antecedentes: string;
    observaciones: string;
    plan_intervencion: string;
  },
): Promise<FichaPsicosocial> {
  return pedir<FichaPsicosocial>(
    `${BASE}/${establecimientoId}/derivaciones-psicosociales/${derivacionId}/ficha`,
    {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(datos),
    },
  );
}

export function crearSeguimientoPsicosocial(
  establecimientoId: string,
  derivacionId: string,
  datos: { fecha?: string | null; descripcion: string },
): Promise<SeguimientoPsicosocial> {
  return pedir<SeguimientoPsicosocial>(
    `${BASE}/${establecimientoId}/derivaciones-psicosociales/${derivacionId}/seguimientos`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(datos),
    },
  );
}
