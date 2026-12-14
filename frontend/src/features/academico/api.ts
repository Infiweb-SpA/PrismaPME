import { pedir } from "../../shared/api/cliente";

export type Curso = {
  id: string;
  anio_escolar_id: string;
  nombre: string;
  nivel: string;
  creado_en: string;
};

export type Estudiante = {
  id: string;
  anio_escolar_id: string;
  curso_id: string;
  run: string;
  nombres: string;
  apellidos: string;
  creado_en: string;
};

const BASE = "/api/establecimientos";

export function listarCursos(
  establecimientoId: string,
  anioEscolarId: string,
): Promise<Curso[]> {
  return pedir<Curso[]>(
    `${BASE}/${establecimientoId}/cursos?anio_escolar_id=${encodeURIComponent(anioEscolarId)}`,
  );
}

export function crearCurso(
  establecimientoId: string,
  datos: { anio_escolar_id: string; nombre: string; nivel: string },
): Promise<Curso> {
  return pedir<Curso>(`${BASE}/${establecimientoId}/cursos`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(datos),
  });
}

export function actualizarCurso(
  establecimientoId: string,
  cursoId: string,
  datos: { nombre?: string; nivel?: string },
): Promise<Curso> {
  return pedir<Curso>(`${BASE}/${establecimientoId}/cursos/${cursoId}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(datos),
  });
}

export function eliminarCurso(
  establecimientoId: string,
  cursoId: string,
): Promise<void> {
  return pedir<void>(`${BASE}/${establecimientoId}/cursos/${cursoId}`, {
    method: "DELETE",
  });
}

export function listarEstudiantes(
  establecimientoId: string,
  anioEscolarId: string,
  cursoId?: string,
): Promise<Estudiante[]> {
  const filtros = new URLSearchParams({ anio_escolar_id: anioEscolarId });
  if (cursoId) {
    filtros.set("curso_id", cursoId);
  }
  return pedir<Estudiante[]>(
    `${BASE}/${establecimientoId}/estudiantes?${filtros.toString()}`,
  );
}

export function crearEstudiante(
  establecimientoId: string,
  datos: {
    anio_escolar_id: string;
    curso_id: string;
    run: string;
    nombres: string;
    apellidos: string;
  },
): Promise<Estudiante> {
  return pedir<Estudiante>(`${BASE}/${establecimientoId}/estudiantes`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(datos),
  });
}

export function actualizarEstudiante(
  establecimientoId: string,
  estudianteId: string,
  datos: { run?: string; nombres?: string; apellidos?: string; curso_id?: string },
): Promise<Estudiante> {
  return pedir<Estudiante>(
    `${BASE}/${establecimientoId}/estudiantes/${estudianteId}`,
    {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(datos),
    },
  );
}

export function eliminarEstudiante(
  establecimientoId: string,
  estudianteId: string,
): Promise<void> {
  return pedir<void>(
    `${BASE}/${establecimientoId}/estudiantes/${estudianteId}`,
    { method: "DELETE" },
  );
}
