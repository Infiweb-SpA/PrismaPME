/**
 * Cliente HTTP único del frontend.
 *
 * Reglas:
 * 1. Rutas relativas: en desarrollo las resuelve el proxy de Vite y en
 *    producción el mismo origen. No hay URL de API embebida ni CORS.
 * 2. Todo error del backend llega como Problem Details (RFC 9457); aquí se
 *    convierte en `ErrorApi` para que la interfaz muestre título y referencia.
 * 3. El access token vive **solo en memoria**. El refresh viaja en una cookie
 *    HttpOnly que el navegador no puede leer: un XSS no puede robarlo. Si una
 *    petición devuelve 401, se renueva con la cookie una sola vez y se repite.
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

let accessToken: string | null = null;

export function guardarAccess(token: string | null): void {
  accessToken = token;
}

export function tokenDeAcceso(): string | null {
  return accessToken;
}

export function olvidarSesion(): void {
  accessToken = null;
}

type RespuestaRefresh = {
  access_token: string;
};

/** Renueva la sesión con la cookie HttpOnly. No lanza: devuelve si lo logró. */
export async function renovarSesion(): Promise<boolean> {
  try {
    const respuesta = await fetch("/api/auth/refresh", {
      method: "POST",
      headers: { "Content-Type": "application/json", Accept: "application/json" },
      credentials: "same-origin",
      body: "{}",
    });
    if (!respuesta.ok) {
      olvidarSesion();
      return false;
    }
    const datos = (await respuesta.json()) as RespuestaRefresh;
    guardarAccess(datos.access_token);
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
  if (accessToken && !cabeceras.has("Authorization")) {
    cabeceras.set("Authorization", `Bearer ${accessToken}`);
  }

  let respuesta: Response;
  try {
    respuesta = await fetch(ruta, {
      credentials: "same-origin",
      ...opciones,
      headers: cabeceras,
    });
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
