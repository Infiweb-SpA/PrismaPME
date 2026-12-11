import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";

import { PaginaEstablecimientos } from "./PaginaEstablecimientos";

const ESTABLECIMIENTO = {
  id: "est-1",
  nombre: "Liceo Bicentenario",
  rut: "76543210-3",
  activo: true,
  creado_en: "2026-12-11T10:00:00Z",
};

const ANIO = {
  id: "anio-1",
  nombre: "2026",
  estado: "PLANIFICACION",
  fecha_inicio: "2026-03-01",
  fecha_fin: "2026-12-31",
  creado_en: "2026-12-11T10:05:00Z",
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
      <PaginaEstablecimientos />
    </QueryClientProvider>,
  );
}

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("PaginaEstablecimientos", () => {
  it("muestra los establecimientos y sus años", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async (ruta: string) => {
        if (ruta === "/api/establecimientos") return json([ESTABLECIMIENTO]);
        if (ruta === "/api/establecimientos/est-1/anios") return json([ANIO]);
        return json({}, 404);
      }),
    );

    renderizar();

    expect(await screen.findByText("Liceo Bicentenario")).toBeInTheDocument();
    expect(await screen.findByText("Planificación")).toBeInTheDocument();
    expect(screen.getByText("01/03/2026")).toBeInTheDocument();
  });

  it("crea un establecimiento y envía solo los campos completados", async () => {
    const espia = vi.fn(async (ruta: string, opciones?: RequestInit) => {
      if (ruta === "/api/establecimientos" && opciones?.method === "POST") {
        return json({ ...ESTABLECIMIENTO, id: "est-2", nombre: "Liceo Nuevo", rut: null }, 201);
      }
      if (ruta === "/api/establecimientos") return json([ESTABLECIMIENTO]);
      return json([]);
    });
    vi.stubGlobal("fetch", espia);

    renderizar();
    const usuario = userEvent.setup();

    await screen.findByText("Liceo Bicentenario");
    await usuario.type(screen.getByLabelText("Nombre"), "Liceo Nuevo");
    await usuario.click(screen.getByRole("button", { name: /agregar establecimiento/i }));

    await waitFor(() => {
      expect(espia).toHaveBeenCalledWith(
        "/api/establecimientos",
        expect.objectContaining({ method: "POST" }),
      );
    });

    const llamada = espia.mock.calls.find(([, opciones]) => opciones?.method === "POST");
    expect(JSON.parse(String(llamada?.[1]?.body))).toEqual({ nombre: "Liceo Nuevo" });
  });

  it("muestra el mensaje del backend cuando hay conflicto", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async (ruta: string, opciones?: RequestInit) => {
        if (opciones?.method === "POST") {
          return json(
            {
              title: "Conflicto",
              detail: "Ya existe un establecimiento con ese RUT.",
              status: 409,
            },
            409,
          );
        }
        if (ruta === "/api/establecimientos") return json([ESTABLECIMIENTO]);
        return json([]);
      }),
    );

    renderizar();
    const usuario = userEvent.setup();

    await screen.findByText("Liceo Bicentenario");
    await usuario.type(screen.getByLabelText("Nombre"), "Otro liceo");
    await usuario.click(screen.getByRole("button", { name: /agregar establecimiento/i }));

    expect(await screen.findByRole("alert")).toHaveTextContent(
      /ya existe un establecimiento/i,
    );
  });

  it("activa un año en planificación", async () => {
    let estado = "PLANIFICACION";
    vi.stubGlobal(
      "fetch",
      vi.fn(async (ruta: string) => {
        if (ruta.endsWith("/activar")) {
          estado = "ACTIVO";
          return json({ ...ANIO, estado });
        }
        if (ruta === "/api/establecimientos") return json([ESTABLECIMIENTO]);
        if (ruta === "/api/establecimientos/est-1/anios") {
          return json([{ ...ANIO, estado }]);
        }
        return json({}, 404);
      }),
    );

    renderizar();
    const usuario = userEvent.setup();

    expect(await screen.findByText("Planificación")).toBeInTheDocument();
    await usuario.click(screen.getByRole("button", { name: /^activar$/i }));

    expect(await screen.findByText("Activo")).toBeInTheDocument();
  });
});
