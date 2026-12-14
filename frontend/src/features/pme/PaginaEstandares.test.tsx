import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";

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

function json(cuerpo: unknown): Response {
  return new Response(JSON.stringify(cuerpo), {
    status: 200,
    headers: { "Content-Type": "application/json" },
  });
}

function renderizar() {
  const cliente = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return render(
    <QueryClientProvider client={cliente}>
      <PaginaEstandares />
    </QueryClientProvider>,
  );
}

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("PaginaEstandares", () => {
  it("muestra dimensiones, subdimensiones y la fuente", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async () => json(CATALOGO)),
    );

    renderizar();

    expect(await screen.findByText("Estándares indicativos")).toBeInTheDocument();
    expect(screen.getByText(/Dimensión 1 · Liderazgo/)).toBeInTheDocument();
    expect(screen.getByText(/1 · Liderazgo del sostenedor/)).toBeInTheDocument();
    expect(screen.getByText("1.1")).toBeInTheDocument();
    expect(screen.getByText(/artículos-207508_estandar\.pdf|articles-207508_estandar\.pdf/)).toBeInTheDocument();
    expect(screen.getAllByText("85").length).toBeGreaterThan(0);
  });

  it("filtra estándares por texto", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async () => json(CATALOGO)),
    );
    renderizar();
    const usuario = userEvent.setup();

    await screen.findByText("1.1");
    await usuario.type(screen.getByLabelText(/buscar estándar/i), "equidad");

    expect(screen.getByText(/Mostrando 1 de 2/)).toBeInTheDocument();
    expect(screen.getByText("8.2")).toBeInTheDocument();
    expect(screen.queryByText("1.1")).not.toBeInTheDocument();
  });
});
