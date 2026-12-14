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

export function obtenerCatalogo(): Promise<CatalogoEstandares> {
  return pedir<CatalogoEstandares>("/api/catalogo/estandares");
}
