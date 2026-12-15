import { pedir } from "../../shared/api/cliente";
import type { HitoDia } from "../dia/api";

export type Tendencia = "MEJORA" | "ESTABLE" | "DESCENSO" | "SIN_DATOS";

export type IndicadorValor = {
  nombre: string;
  puntaje: number;
};

export type IndicadorPromedio = {
  nombre: string;
  promedio: number;
  cantidad: number;
};

export type DistribucionLogros = {
  bajo: number;
  medio: number;
  alto: number;
};

export type HitoEstudiante = {
  hito: HitoDia;
  con_resultado: boolean;
  puntaje_global: number | null;
  indicadores: IndicadorValor[];
};

export type TramoEstudiante = {
  desde: HitoDia;
  hasta: HitoDia;
  variacion: number | null;
  tendencia: Tendencia;
};

export type PeriodoAcademico = {
  periodo: string;
  registros: number;
  promedio_notas: number | null;
  promedio_asistencia: number | null;
};

export type AcademicoEstudiante = {
  periodos: PeriodoAcademico[];
  promedio_notas: number | null;
  promedio_asistencia: number | null;
  registros: number;
};

export type HabilidadesEstudiante = {
  promedio_logro: number | null;
  evaluaciones: number;
};

export type ComparativaEstudiante = {
  anio_escolar_id: string;
  estudiante_id: string;
  run: string;
  nombres: string;
  apellidos: string;
  curso_id: string;
  curso: string;
  hitos: HitoEstudiante[];
  tramos: TramoEstudiante[];
  variacion_total: number | null;
  tendencia_total: Tendencia;
  academico: AcademicoEstudiante;
  habilidades: HabilidadesEstudiante;
};

export type MetricaHito = {
  hito: HitoDia;
  con_resultado: number;
  promedio_global: number | null;
  minimo_global: number | null;
  maximo_global: number | null;
  distribucion: DistribucionLogros;
  indicadores: IndicadorPromedio[];
};

export type AcademicoGrupo = {
  registros: number;
  promedio_notas: number | null;
  promedio_asistencia: number | null;
};

export type HabilidadesGrupo = {
  evaluaciones: number;
  promedio_logro: number | null;
};

export type CursoComparativa = {
  curso_id: string;
  curso: string;
  nivel: string;
  total_estudiantes: number;
  hitos: MetricaHito[];
  academico: AcademicoGrupo;
  habilidades: HabilidadesGrupo;
};

export type NivelComparativa = {
  nivel: string;
  cursos: string[];
  total_estudiantes: number;
  hitos: MetricaHito[];
  academico: AcademicoGrupo;
  habilidades: HabilidadesGrupo;
};

const BASE = "/api/establecimientos";

export function obtenerComparativaEstudiante(
  establecimientoId: string,
  estudianteId: string,
  anioEscolarId: string,
): Promise<ComparativaEstudiante> {
  const parametros = new URLSearchParams({ anio_escolar_id: anioEscolarId });
  return pedir<ComparativaEstudiante>(
    `${BASE}/${establecimientoId}/comparativas/estudiante/${estudianteId}?${parametros.toString()}`,
  );
}

export function listarComparativasCursos(
  establecimientoId: string,
  anioEscolarId: string,
): Promise<CursoComparativa[]> {
  const parametros = new URLSearchParams({ anio_escolar_id: anioEscolarId });
  return pedir<CursoComparativa[]>(
    `${BASE}/${establecimientoId}/comparativas/cursos?${parametros.toString()}`,
  );
}

export function listarComparativasNiveles(
  establecimientoId: string,
  anioEscolarId: string,
): Promise<NivelComparativa[]> {
  const parametros = new URLSearchParams({ anio_escolar_id: anioEscolarId });
  return pedir<NivelComparativa[]>(
    `${BASE}/${establecimientoId}/comparativas/niveles?${parametros.toString()}`,
  );
}
