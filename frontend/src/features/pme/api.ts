import { pedir } from "../../shared/api/cliente";

export type EstandarCatalogo = {
  codigo: string;
  enunciado: string;
  fuente_pagina: number;
};

export type SubdimensionCatalogo = {
  numero: number;
  nombre: string;
  estandares: EstandarCatalogo[];
};

export type DimensionCatalogo = {
  numero: number;
  nombre: string;
  subdimensiones: SubdimensionCatalogo[];
};

export type CatalogoEstandares = {
  fuente_documento: string;
  fuente_archivo: string;
  total_estandares: number;
  dimensiones: DimensionCatalogo[];
};

export type EstandarSeleccionado = {
  codigo: string;
  enunciado: string;
  fuente_pagina: number;
  subdimension: string;
  dimension: string;
};

export type SeleccionAnual = {
  anio_escolar_id: string;
  pme_anual_id: string | null;
  total: number;
  estandares: EstandarSeleccionado[];
};

export function obtenerCatalogo(): Promise<CatalogoEstandares> {
  return pedir<CatalogoEstandares>("/api/catalogo/estandares");
}

export function obtenerSeleccion(
  establecimientoId: string,
  anioEscolarId: string,
): Promise<SeleccionAnual> {
  return pedir<SeleccionAnual>(
    `/api/establecimientos/${establecimientoId}/pme?anio_escolar_id=${encodeURIComponent(anioEscolarId)}`,
  );
}

export function seleccionarEstandar(
  establecimientoId: string,
  anioEscolarId: string,
  codigo: string,
): Promise<EstandarSeleccionado> {
  return pedir<EstandarSeleccionado>(
    `/api/establecimientos/${establecimientoId}/pme/estandares`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ anio_escolar_id: anioEscolarId, codigo }),
    },
  );
}

export function retirarEstandar(
  establecimientoId: string,
  anioEscolarId: string,
  codigo: string,
): Promise<void> {
  return pedir<void>(
    `/api/establecimientos/${establecimientoId}/pme/estandares/${encodeURIComponent(codigo)}?anio_escolar_id=${encodeURIComponent(anioEscolarId)}`,
    { method: "DELETE" },
  );
}

export type AccionPme = {
  id: string;
  anio_escolar_id: string;
  codigo_estandar: string;
  nombre: string;
  descripcion: string;
  meta: string;
  responsable: string;
  fecha_inicio: string | null;
  fecha_fin: string | null;
  presupuesto_clp: number;
  requiere_evidencia: boolean;
  creado_en: string;
};

export type AccionPmeDatos = {
  anio_escolar_id: string;
  codigo_estandar: string;
  nombre: string;
  descripcion: string;
  meta: string;
  responsable: string;
  fecha_inicio: string | null;
  fecha_fin: string | null;
  presupuesto_clp: number;
  requiere_evidencia: boolean;
};

export function listarAcciones(
  establecimientoId: string,
  anioEscolarId: string,
): Promise<AccionPme[]> {
  return pedir<AccionPme[]>(
    `/api/establecimientos/${establecimientoId}/pme/acciones?anio_escolar_id=${encodeURIComponent(anioEscolarId)}`,
  );
}

export function crearAccion(
  establecimientoId: string,
  datos: AccionPmeDatos,
): Promise<AccionPme> {
  return pedir<AccionPme>(
    `/api/establecimientos/${establecimientoId}/pme/acciones`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(datos),
    },
  );
}

export function actualizarAccion(
  establecimientoId: string,
  accionId: string,
  datos: Partial<Omit<AccionPmeDatos, "anio_escolar_id">>,
): Promise<AccionPme> {
  return pedir<AccionPme>(
    `/api/establecimientos/${establecimientoId}/pme/acciones/${accionId}`,
    {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(datos),
    },
  );
}

export function eliminarAccion(
  establecimientoId: string,
  accionId: string,
): Promise<void> {
  return pedir<void>(
    `/api/establecimientos/${establecimientoId}/pme/acciones/${accionId}`,
    { method: "DELETE" },
  );
}
