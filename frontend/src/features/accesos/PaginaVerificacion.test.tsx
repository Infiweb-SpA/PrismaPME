import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { afterEach, describe, expect, it, vi } from "vitest";

import { PaginaVerificacion } from "./PaginaVerificacion";

const HASH = "b".repeat(64);

const COMPROBANTE = {
  id: "ev-1",
  hash_sha256: HASH,
  metodo: "ENLACE",
  firmado_en: "2026-12-14T12:10:00Z",
  run: "12345678-5",
  titulo: "Salida al museo",
  tipo: "SALIDA",
  establecimiento: "Liceo Bicentenario",
  integra: true,
};

function json(cuerpo: unknown, estado = 200): Response {
  return new Response(JSON.stringify(cuerpo), {
    status: estado,
    headers: { "Content-Type": "application/json" },
  });
}

function renderizar() {
  const cliente = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return render(
    <QueryClientProvider client={cliente}>
      <MemoryRouter initialEntries={["/v/ev-1"]}>
        <Routes>
          <Route path="/v/:evidenciaId" element={<PaginaVerificacion />} />
        </Routes>
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("PaginaVerificacion", () => {
  it("muestra el comprobante verificado", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async () => json(COMPROBANTE)),
    );

    renderizar();

    expect(await screen.findByText("Comprobante de firma")).toBeInTheDocument();
    expect(screen.getByText("Íntegra")).toBeInTheDocument();
    expect(screen.getByText("Salida al museo")).toBeInTheDocument();
    expect(screen.getByText("12345678-5")).toBeInTheDocument();
    expect(screen.getByText(HASH)).toBeInTheDocument();
    expect(
      screen.getByText(/la huella se recalcula en cada consulta/i),
    ).toBeInTheDocument();
  });

  it("avisa cuando el comprobante no existe", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async () =>
        json(
          { title: "No encontrado", detail: "La evidencia no existe.", status: 404 },
          404,
        ),
      ),
    );

    renderizar();

    expect(
      await screen.findByText("Comprobante no disponible"),
    ).toBeInTheDocument();
    expect(screen.getByRole("alert")).toHaveTextContent(/no existe/i);
  });
});
