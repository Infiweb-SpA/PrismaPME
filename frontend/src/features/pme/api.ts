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
