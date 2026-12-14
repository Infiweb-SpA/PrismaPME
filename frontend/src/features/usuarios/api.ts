import { pedir } from "../../shared/api/cliente";

export const ROLES = [
  "SOSTENEDOR",
  "DIRECTOR",
  "UTP",
  "DOCENTE",
  "PSICOSOCIAL",
] as const;

export type Rol = (typeof ROLES)[number];

export type Usuario = {
  id: string;
  nombre: string;
  correo: string;
  activo: boolean;
  creado_en: string;
};

export type Asignacion = {
  usuario_id: string;
  nombre: string;
  correo: string;
  rol: Rol;
};

const BASE = "/api/usuarios";

function conCuerpo(datos: unknown, metodo: "POST" | "PATCH" = "POST"): RequestInit {
  return {
    method: metodo,
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(datos),
  };
}

export function listarUsuarios(): Promise<Usuario[]> {
  return pedir<Usuario[]>(BASE);
}

export function crearUsuario(datos: {
  nombre: string;
  correo: string;
  clave: string;
}): Promise<Usuario> {
  return pedir<Usuario>(BASE, conCuerpo(datos));
}

export function cambiarActivo(usuarioId: string, activo: boolean): Promise<Usuario> {
  return pedir<Usuario>(`${BASE}/${usuarioId}`, conCuerpo({ activo }, "PATCH"));
}

export function listarAsignaciones(establecimientoId: string): Promise<Asignacion[]> {
  return pedir<Asignacion[]>(
    `/api/establecimientos/${establecimientoId}/usuarios`,
  );
}

export function asignarRol(
  establecimientoId: string,
  usuarioId: string,
  rol: Rol,
): Promise<void> {
  return pedir<void>(
    `/api/establecimientos/${establecimientoId}/usuarios/${usuarioId}/roles`,
    conCuerpo({ rol }),
  );
}

export function revocarRol(
  establecimientoId: string,
  usuarioId: string,
  rol: Rol,
): Promise<void> {
  return pedir<void>(
    `/api/establecimientos/${establecimientoId}/usuarios/${usuarioId}/roles/${rol}`,
    { method: "DELETE" },
  );
}
