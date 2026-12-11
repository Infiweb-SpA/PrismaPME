import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import {
  ErrorApi,
  guardarTokens,
  limpiarTokens,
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
});

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("pedir", () => {
  it("devuelve el cuerpo cuando la respuesta es correcta", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(respuestaJson({ status: "ok" })));

    await expect(pedir("/health")).resolves.toEqual({ status: "ok" });
  });

  it("envía la cabecera Accept por defecto", async () => {
    const espia = vi.fn().mockResolvedValue(respuestaJson({}));
    vi.stubGlobal("fetch", espia);

    await pedir("/health");

    const cabeceras = espia.mock.calls[0]?.[1]?.headers as Headers;
    expect(cabeceras.get("Accept")).toBe("application/json");
  });

  it("agrega el token de acceso cuando hay sesión", async () => {
    guardarTokens("access-1", "refresh-1");
    const espia = vi.fn().mockResolvedValue(respuestaJson({}));
    vi.stubGlobal("fetch", espia);

    await pedir("/api/establecimientos");

    const cabeceras = espia.mock.calls[0]?.[1]?.headers as Headers;
    expect(cabeceras.get("Authorization")).toBe("Bearer access-1");
  });

  it("no agrega Authorization si no hay sesión", async () => {
    const espia = vi.fn().mockResolvedValue(respuestaJson({}));
    vi.stubGlobal("fetch", espia);

    await pedir("/api/establecimientos");

    const cabeceras = espia.mock.calls[0]?.[1]?.headers as Headers;
    expect(cabeceras.has("Authorization")).toBe(false);
  });

  it("renueva la sesión y repite una vez tras un 401", async () => {
    guardarTokens("access-vencido", "refresh-1");
    let intentos = 0;
    const espia = vi.fn(async (ruta: string) => {
      if (ruta === "/api/auth/refresh") {
        return respuestaJson({ access_token: "access-nuevo", refresh_token: "refresh-2" });
      }
      intentos += 1;
      return intentos === 1 ? respuestaJson({ title: "No autenticado" }, 401) : respuestaJson({ ok: true });
    });
    vi.stubGlobal("fetch", espia);

    await expect(pedir("/api/establecimientos")).resolves.toEqual({ ok: true });
    expect(tokenDeAcceso()).toBe("access-nuevo");
  });

  it("limpia la sesión si el refresco falla", async () => {
    guardarTokens("access-vencido", "refresh-1");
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
    limpiarTokens();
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
