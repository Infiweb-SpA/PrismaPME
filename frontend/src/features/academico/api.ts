import { pedir } from "../../shared/api/cliente";

export type Curso = {
  id: string;
  anio_escolar_id: string;
  nombre: string;
  nivel: string;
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
