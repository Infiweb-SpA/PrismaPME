import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { ProveedorEstablecimiento } from "../nucleo/contextoEstablecimiento";
import { PaginaAccesos } from "./PaginaAccesos";

const ESTABLECIMIENTO = {
  id: "est-1",
  nombre: "Liceo Bicentenario",
  rut: null,
  activo: true,
  creado_en: "2026-12-14T10:00:00Z",
};

const SESION = {
  id: "s-1",
  tipo: "SALIDA",
  titulo: "Salida al museo",
  expira_en: "2099-12-14T13:30:00Z",
  cerrada_en: null,
  creado_en: "2026-12-14T12:00:00Z",
};

function json(cuerpo: unknown, estado = 200): Response {
  return new Response(JSON.stringify(cuerpo), {
    status: estado,
    headers: { "Content-Type": "application/json" },
  });
}

function renderizar() {
  const cliente = new QueryClient({
    defaultOptions: { queries: { retry: false }, mutations: { retry: false } },
  });
  return render(
    <QueryClientProvider client={cliente}>
      <ProveedorEstablecimiento>
        <PaginaAccesos />
      </ProveedorEstablecimiento>
    </QueryClientProvider>,
  );
}

beforeEach(() => {
  localStorage.clear();
});

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("PaginaAccesos", () => {
  it("lista las actividades con su estado", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async (ruta: string) => {
        if (ruta === "/api/establecimientos") return json([ESTABLECIMIENTO]);
        if (ruta === "/api/establecimientos/est-1/accesos") return json([SESION]);
        return json([], 200);
      }),
    );

    renderizar();

    expect(await screen.findByText("Salida al museo")).toBeInTheDocument();
    expect(screen.getByText("Abierta")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /cerrar/i })).toBeInTheDocument();
  });

  it("crea un enlace y muestra la URL con el token", async () => {
    const espia = vi.fn(async (ruta: string, opciones?: RequestInit) => {
      if (ruta === "/api/establecimientos") return json([ESTABLECIMIENTO]);
      if (ruta === "/api/establecimientos/est-1/accesos" && opciones?.method === "POST") {
        return json({ ...SESION, id: "s-2", token: "tok-abc" }, 201);
      }
      if (ruta === "/api/establecimientos/est-1/accesos") return json([SESION]);
      return json([]);
    });
    vi.stubGlobal("fetch", espia);
    renderizar();
    const usuario = userEvent.setup();

    await screen.findByText("Salida al museo");
    await usuario.type(
      screen.getByLabelText("Título"),
      "Salida al Museo de Historia Natural",
    );
    await usuario.click(screen.getByRole("button", { name: /crear enlace/i }));

    await waitFor(() => {
      expect(screen.getByText(/\/p\/tok-abc/)).toBeInTheDocument();
    });
  });

  it("muestra un enlace vencido como vencido", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async (ruta: string) => {
        if (ruta === "/api/establecimientos") return json([ESTABLECIMIENTO]);
        if (ruta === "/api/establecimientos/est-1/accesos") {
          return json([{ ...SESION, expira_en: "2020-01-01T00:00:00Z" }]);
        }
        return json([]);
      }),
    );

    renderizar();

    expect(await screen.findByText("Vencida")).toBeInTheDocument();
  });

  it("muestra la evidencia de cada firma y su integridad", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async (ruta: string) => {
        if (ruta === "/api/establecimientos") return json([ESTABLECIMIENTO]);
        if (ruta === "/api/establecimientos/est-1/accesos") return json([SESION]);
        if (ruta === "/api/establecimientos/est-1/accesos/s-1/registros") {
          return json([
            {
              id: "r-1",
              run: "12345678-5",
              nombre: "Ana Pérez",
              creado_en: "2026-12-14T12:10:00Z",
              evidencia: {
                id: "ev-1",
                hash_sha256: "a".repeat(64),
                metodo: "ENLACE",
                firmado_en: "2026-12-14T12:10:00Z",
                ip: "10.0.0.5",
                dispositivo: "Android 14",
                integra: true,
              },
            },
          ]);
        }
        return json([]);
      }),
    );
    renderizar();
    const usuario = userEvent.setup();

    await screen.findByText("Salida al museo");
    await usuario.click(screen.getByRole("button", { name: /registros/i }));

    expect(await screen.findByText("Íntegra")).toBeInTheDocument();
    expect(screen.getByText("aaaaaaaaaaaa…")).toBeInTheDocument();

    const escribir = vi.fn();
    Object.defineProperty(navigator, "clipboard", {
      value: { writeText: escribir },
      configurable: true,
    });
    await usuario.click(screen.getByRole("button", { name: /copiar huella/i }));
    expect(escribir).toHaveBeenCalledWith("a".repeat(64));
  });
});
