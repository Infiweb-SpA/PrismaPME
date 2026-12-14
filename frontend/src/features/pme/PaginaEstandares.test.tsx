import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { ProveedorEstablecimiento } from "../nucleo/contextoEstablecimiento";
import { PaginaEstandares } from "./PaginaEstandares";

const CATALOGO = {
  fuente_documento: "Decreto Supremo de Educación N° 27/2020 — Estándares",
  fuente_archivo: "docs/articles-207508_estandar.pdf",
  total_estandares: 2,
  dimensiones: [
    {
      numero: 1,
      nombre: "Liderazgo",
      subdimensiones: [
        {
          numero: 1,
          nombre: "Liderazgo del sostenedor",
          estandares: [
            {
              codigo: "1.1",
              enunciado: "El sostenedor se responsabiliza por el Proyecto Educativo.",
              fuente_pagina: 33,
            },
          ],
        },
      ],
    },
    {
      numero: 3,
      nombre: "Formación y convivencia",
      subdimensiones: [
        {
          numero: 8,
          nombre: "Convivencia",
          estandares: [
            {
              codigo: "8.2",
              enunciado: "El equipo promueve la diversidad y la equidad de género.",
              fuente_pagina: 85,
            },
          ],
        },
      ],
    },
  ],
};

const ESTABLECIMIENTO = {
  id: "est-1",
  nombre: "Liceo Bicentenario",
  rut: null,
  activo: true,
  creado_en: "2026-12-14T10:00:00Z",
};

const ANIO = {
  id: "anio-1",
  nombre: "2026",
  estado: "ACTIVO",
  fecha_inicio: null,
  fecha_fin: null,
  creado_en: "2026-12-14T10:00:00Z",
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
        <PaginaEstandares />
      </ProveedorEstablecimiento>
    </QueryClientProvider>,
  );
}

function soloCatalogo() {
  return vi.fn(async (ruta: string) => {
    if (ruta === "/api/establecimientos") return json([]);
    if (ruta === "/api/catalogo/estandares") return json(CATALOGO);
    return json({}, 404);
  });
}

beforeEach(() => {
  localStorage.clear();
});

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("PaginaEstandares", () => {
  it("muestra dimensiones, subdimensiones y la fuente", async () => {
    vi.stubGlobal("fetch", soloCatalogo());

    renderizar();

    expect(await screen.findByText("Estándares indicativos")).toBeInTheDocument();
    expect(screen.getByText(/Dimensión 1 · Liderazgo/)).toBeInTheDocument();
    expect(screen.getByText(/1 · Liderazgo del sostenedor/)).toBeInTheDocument();
    expect(screen.getByText("1.1")).toBeInTheDocument();
    expect(
      screen.getByText(/articles-207508_estandar\.pdf/),
    ).toBeInTheDocument();
    expect(screen.getAllByText("85").length).toBeGreaterThan(0);
  });

  it("filtra estándares por texto", async () => {
    vi.stubGlobal("fetch", soloCatalogo());
    renderizar();
    const usuario = userEvent.setup();

    await screen.findByText("1.1");
    await usuario.type(screen.getByLabelText(/buscar estándar/i), "equidad");

    expect(screen.getByText(/Mostrando 1 de 2/)).toBeInTheDocument();
    expect(screen.getByText("8.2")).toBeInTheDocument();
    expect(screen.queryByText("1.1")).not.toBeInTheDocument();
  });

  it("selecciona y retira un estándar para el año", async () => {
    const seleccionados: unknown[] = [];
    const espia = vi.fn(async (ruta: string, opciones?: RequestInit) => {
      if (ruta === "/api/establecimientos") return json([ESTABLECIMIENTO]);
      if (ruta === "/api/establecimientos/est-1/anios") return json([ANIO]);
      if (ruta === "/api/catalogo/estandares") return json(CATALOGO);
      if (ruta.startsWith("/api/establecimientos/est-1/pme?")) {
        return json({
          anio_escolar_id: "anio-1",
          pme_anual_id: seleccionados.length ? "pme-1" : null,
          total: seleccionados.length,
          estandares: seleccionados,
        });
      }
      if (
        ruta === "/api/establecimientos/est-1/pme/estandares" &&
        opciones?.method === "POST"
      ) {
        const creado = {
          codigo: "8.2",
          enunciado: "El equipo promueve la diversidad y la equidad de género.",
          fuente_pagina: 85,
          subdimension: "Convivencia",
          dimension: "Formación y convivencia",
        };
        seleccionados.push(creado);
        return json(creado, 201);
      }
      if (
        ruta.startsWith("/api/establecimientos/est-1/pme/estandares/8.2") &&
        opciones?.method === "DELETE"
      ) {
        seleccionados.length = 0;
        return new Response(null, { status: 204 });
      }
      return json({}, 404);
    });
    vi.stubGlobal("fetch", espia);
    renderizar();
    const usuario = userEvent.setup();

    expect(
      await screen.findByText(/0 estándares seleccionados en el año/i),
    ).toBeInTheDocument();
    const botonesSeleccionar = screen.getAllByRole("button", {
      name: /^seleccionar$/i,
    });
    await usuario.click(botonesSeleccionar[1]);

    expect(
      await screen.findByText(/1 estándares seleccionados en el año/i),
    ).toBeInTheDocument();
    const llamada = espia.mock.calls.find(
      ([ruta, opciones]) =>
        ruta === "/api/establecimientos/est-1/pme/estandares" &&
        opciones?.method === "POST",
    );
    expect(JSON.parse(String(llamada?.[1]?.body))).toEqual({
      anio_escolar_id: "anio-1",
      codigo: "8.2",
    });

    const botonesRetirar = screen.getAllByRole("button", { name: /^retirar$/i });
    await usuario.click(botonesRetirar[0]);
    expect(
      await screen.findByText(/0 estándares seleccionados en el año/i),
    ).toBeInTheDocument();
  });
});
