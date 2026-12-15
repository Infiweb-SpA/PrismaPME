import { pedir } from "../../shared/api/cliente";

export type HitoDia = "INICIAL" | "INTERMEDIO" | "FINAL";

export const HITOS_DIA: { valor: HitoDia; etiqueta: string }[] = [
  { valor: "INICIAL", etiqueta: "Inicial" },
  { valor: "INTERMEDIO", etiqueta: "Intermedio" },
  { valor: "FINAL", etiqueta: "Final" },
];

export type IndicadorDia = {
  id: string;
  nombre: string;
  puntaje: number;
};

export type IndicadorDiaEntrada = {
  nombre: string;
  puntaje: number;
};

export type ResultadoDia = {
  id: string;
  anio_escolar_id: string;
  hito: HitoDia;
  estudiante_id: string;
  run: string;
  nombres: string;
  apellidos: string;
  curso_id: string;
  curso: string;
  puntaje_global: number | null;
  indicadores: IndicadorDia[];
  creado_en: string;
  actualizado_en: string;
};

export type ResumenCursoDia = {
  curso_id: string;
  curso: string;
  total_estudiantes: number;
  con_resultado: number;
  promedio_global: number | null;
};

export type FiltrosResultadoDia = {
  hito?: HitoDia;
  cursoId?: string;
  estudianteId?: string;
};

const BASE = "/api/establecimientos";

export function listarResultadosDia(
  establecimientoId: string,
  anioEscolarId: string,
  filtros?: FiltrosResultadoDia,
): Promise<ResultadoDia[]> {
  const parametros = new URLSearchParams({ anio_escolar_id: anioEscolarId });
  if (filtros?.hito) parametros.set("hito", filtros.hito);
  if (filtros?.cursoId) parametros.set("curso_id", filtros.cursoId);
  if (filtros?.estudianteId) {
    parametros.set("estudiante_id", filtros.estudianteId);
  }
  return pedir<ResultadoDia[]>(
    `${BASE}/${establecimientoId}/resultados-dia?${parametros.toString()}`,
  );
}

export function obtenerResumenDia(
  establecimientoId: string,
  anioEscolarId: string,
  hito: HitoDia,
): Promise<ResumenCursoDia[]> {
  const parametros = new URLSearchParams({
    anio_escolar_id: anioEscolarId,
    hito,
  });
  return pedir<ResumenCursoDia[]>(
    `${BASE}/${establecimientoId}/resultados-dia/resumen?${parametros.toString()}`,
  );
}

export function crearResultadoDia(
  establecimientoId: string,
  datos: {
    anio_escolar_id: string;
    estudiante_id: string;
    hito: HitoDia;
    puntaje_global: number | null;
    indicadores: IndicadorDiaEntrada[];
  },
): Promise<ResultadoDia> {
  return pedir<ResultadoDia>(
    `${BASE}/${establecimientoId}/resultados-dia`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(datos),
    },
  );
}

export function actualizarResultadoDia(
  establecimientoId: string,
  resultadoId: string,
  datos: {
    puntaje_global?: number | null;
    indicadores?: IndicadorDiaEntrada[];
  },
): Promise<ResultadoDia> {
  return pedir<ResultadoDia>(
    `${BASE}/${establecimientoId}/resultados-dia/${resultadoId}`,
    {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(datos),
    },
  );
}

export function eliminarResultadoDia(
  establecimientoId: string,
  resultadoId: string,
): Promise<void> {
  return pedir<void>(
    `${BASE}/${establecimientoId}/resultados-dia/${resultadoId}`,
    { method: "DELETE" },
  );
}
