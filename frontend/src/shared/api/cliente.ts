/**
 * Cliente HTTP único del frontend.
 *
 * Dos reglas:
 * 1. Las rutas son relativas: en desarrollo las resuelve el proxy de Vite y en
 *    producción el mismo origen. No hay URL de API embebida ni CORS.
 * 2. Todo error del backend llega como Problem Details (RFC 9457); aquí se
 *    convierte en `ErrorApi` para que la interfaz pueda mostrar `titulo` y
 *    `referencia` (el X-Request-ID) sin conocer el formato.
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

export async function pedir<T>(ruta: string, opciones: RequestInit = {}): Promise<T> {
  const cabeceras = new Headers(opciones.headers);
  if (!cabeceras.has("Accept")) {
    cabeceras.set("Accept", "application/json");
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
