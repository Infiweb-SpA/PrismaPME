import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import {
  ErrorApi,
  guardarAccess,
  olvidarSesion,
  pedir,
  tokenDeAcceso,
} from "./cliente";

function respuestaJson(cuerpo: unknown, estado = 200): Response {
  return new Response(JSON.stringify(cuerpo), {
    status: estado,
    headers: { "Content-Type": "application/json" },
  });
}

beforeEach(() => {
  localStorage.clear();
  olvidarSesion();
});

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("pedir", () => {
  it("devuelve el cuerpo cuando la respuesta es correcta", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(respuestaJson({ status: "ok" })));

    await expect(pedir("/health")).resolves.toEqual({ status: "ok" });
  });

  it("envía Accept y credenciales del mismo origen", async () => {
    const espia = vi.fn().mockResolvedValue(respuestaJson({}));
    vi.stubGlobal("fetch", espia);

    await pedir("/health");

    const opciones = espia.mock.calls[0]?.[1];
    const cabeceras = opciones?.headers as Headers;
    expect(cabeceras.get("Accept")).toBe("application/json");
    expect(opciones?.credentials).toBe("same-origin");
  });

  it("agrega el access token en memoria", async () => {
    guardarAccess("access-1");
    const espia = vi.fn().mockResolvedValue(respuestaJson({}));
    vi.stubGlobal("fetch", espia);

    await pedir("/api/establecimientos");

    const cabeceras = espia.mock.calls[0]?.[1]?.headers as Headers;
    expect(cabeceras.get("Authorization")).toBe("Bearer access-1");
    // Nunca se persiste en localStorage.
    expect(localStorage.length).toBe(0);
  });

  it("no agrega Authorization si no hay sesión", async () => {
    const espia = vi.fn().mockResolvedValue(respuestaJson({}));
    vi.stubGlobal("fetch", espia);

    await pedir("/api/establecimientos");

    const cabeceras = espia.mock.calls[0]?.[1]?.headers as Headers;
    expect(cabeceras.has("Authorization")).toBe(false);
  });

  it("renueva con la cookie y repite una vez tras un 401", async () => {
    guardarAccess("access-vencido");
    let intentos = 0;
    const espia = vi.fn(async (ruta: string, _opciones?: RequestInit) => {
      if (ruta === "/api/auth/refresh") {
        return respuestaJson({ access_token: "access-nuevo" });
      }
      intentos += 1;
      return intentos === 1
        ? respuestaJson({ title: "No autenticado" }, 401)
        : respuestaJson({ ok: true });
    });
    vi.stubGlobal("fetch", espia);

    await expect(pedir("/api/establecimientos")).resolves.toEqual({ ok: true });
    expect(tokenDeAcceso()).toBe("access-nuevo");

    const renovacion = espia.mock.calls.find(
      ([ruta]) => ruta === "/api/auth/refresh",
    );
    expect(renovacion?.[1]?.credentials).toBe("same-origin");
    expect(renovacion?.[1]?.body).toBe("{}");
  });

  it("olvida la sesión si el refresco falla", async () => {
    guardarAccess("access-vencido");
    vi.stubGlobal(
      "fetch",
      vi.fn(async (ruta: string) =>
        ruta === "/api/auth/refresh"
          ? respuestaJson({ title: "No autenticado" }, 401)
          : respuestaJson({ title: "No autenticado" }, 401),
      ),
    );

    const error = (await pedir("/api/establecimientos").catch((causa: unknown) => causa)) as ErrorApi;

    expect(error).toBeInstanceOf(ErrorApi);
    expect(error.estado).toBe(401);
    expect(tokenDeAcceso()).toBeNull();
  });

  it("convierte un problema del backend en ErrorApi con su referencia", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        respuestaJson(
          {
            title: "No encontrado",
            detail: "Ruta no encontrada.",
            status: 404,
            request_id: "abc-123",
          },
          404,
        ),
      ),
    );

    const error = (await pedir("/no-existe").catch((causa: unknown) => causa)) as ErrorApi;

    expect(error).toBeInstanceOf(ErrorApi);
    expect(error.estado).toBe(404);
    expect(error.message).toBe("No encontrado");
    expect(error.detalle).toBe("Ruta no encontrada.");
    expect(error.referencia).toBe("abc-123");
  });

  it("informa cuando el servidor no responde", async () => {
    vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new TypeError("Failed to fetch")));

    const error = (await pedir("/health").catch((causa: unknown) => causa)) as ErrorApi;

    expect(error).toBeInstanceOf(ErrorApi);
    expect(error.estado).toBe(0);
    expect(error.message).toMatch(/sin conexión/i);
  });

  it("usa un detalle genérico si el error no trae cuerpo", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(new Response("", { status: 502 })));

    const error = (await pedir("/health").catch((causa: unknown) => causa)) as ErrorApi;

    expect(error.message).toBe("Error inesperado");
    expect(error.detalle).toContain("502");
  });
});
