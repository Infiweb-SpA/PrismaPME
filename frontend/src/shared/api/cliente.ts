/**
 * Cliente HTTP único del frontend.
 *
 * Tres reglas:
 * 1. Rutas relativas: en desarrollo las resuelve el proxy de Vite y en
 *    producción el mismo origen. No hay URL de API embebida ni CORS.
 * 2. Todo error del backend llega como Problem Details (RFC 9457); aquí se
 *    convierte en `ErrorApi` para que la interfaz muestre título y referencia.
 * 3. Si una petición devuelve 401, se intenta renovar la sesión una sola vez
 *    con el refresh token y se repite la petición.
 */

export type Problema = {
  type?: string;
  title?: string;
  status?: number;
  detail?: string;
  instance?: string;
  request_id?: string;
};

export class ErrorApi extends Error {
  readonly estado: number;
  readonly detalle: string;
  readonly referencia: string | undefined;

  constructor(estado: number, titulo: string, detalle: string, referencia?: string) {
    super(titulo);
    this.name = "ErrorApi";
    this.estado = estado;
    this.detalle = detalle;
    this.referencia = referencia;
  }
}

const CLAVE_ACCESS = "prismapme.access";
const CLAVE_REFRESH = "prismapme.refresh";

export function guardarTokens(access: string, refresh: string): void {
  localStorage.setItem(CLAVE_ACCESS, access);
  localStorage.setItem(CLAVE_REFRESH, refresh);
}

export function limpiarTokens(): void {
  localStorage.removeItem(CLAVE_ACCESS);
  localStorage.removeItem(CLAVE_REFRESH);
}

export function tokenDeAcceso(): string | null {
  return localStorage.getItem(CLAVE_ACCESS);
}

export function tokenDeRefresco(): string | null {
  return localStorage.getItem(CLAVE_REFRESH);
}

export function haySesion(): boolean {
  return Boolean(tokenDeAcceso());
}

type RespuestaRefresh = {
  access_token: string;
  refresh_token: string;
};

async function renovarSesion(): Promise<boolean> {
  const refresco = tokenDeRefresco();
  if (!refresco) {
    return false;
  }

  try {
    const respuesta = await fetch("/api/auth/refresh", {
      method: "POST",
      headers: { "Content-Type": "application/json", Accept: "application/json" },
      body: JSON.stringify({ refresh_token: refresco }),
    });
    if (!respuesta.ok) {
      limpiarTokens();
      return false;
    }
    const datos = (await respuesta.json()) as RespuestaRefresh;
    guardarTokens(datos.access_token, datos.refresh_token);
    return true;
  } catch {
    return false;
  }
}

export async function pedir<T>(
  ruta: string,
  opciones: RequestInit = {},
  reintentar = true,
): Promise<T> {
  const cabeceras = new Headers(opciones.headers);
  if (!cabeceras.has("Accept")) {
    cabeceras.set("Accept", "application/json");
  }
  const acceso = tokenDeAcceso();
  if (acceso && !cabeceras.has("Authorization")) {
    cabeceras.set("Authorization", `Bearer ${acceso}`);
  }

  let respuesta: Response;
  try {
    respuesta = await fetch(ruta, { ...opciones, headers: cabeceras });
  } catch {
    throw new ErrorApi(
      0,
      "Sin conexión con el servidor",
      "No se pudo contactar la API. Verifica que esté corriendo en el puerto 8000.",
    );
  }

  if (respuesta.status === 401 && reintentar && !ruta.startsWith("/api/auth/")) {
    if (await renovarSesion()) {
      return pedir<T>(ruta, opciones, false);
    }
  }

  if (!respuesta.ok) {
    let problema: Problema = {};
    try {
      problema = (await respuesta.json()) as Problema;
    } catch {
      problema = {};
    }
    throw new ErrorApi(
      respuesta.status,
      problema.title ?? "Error inesperado",
      problema.detail ?? `El servidor respondió ${respuesta.status}.`,
      problema.request_id,
    );
  }

  if (respuesta.status === 204) {
    return undefined as T;
  }

  return (await respuesta.json()) as T;
}
