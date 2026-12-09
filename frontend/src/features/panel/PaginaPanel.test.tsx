import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import { PaginaPanel } from "./PaginaPanel";

function respuestaJson(cuerpo: unknown, estado = 200): Response {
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
      <PaginaPanel />
    </QueryClientProvider>,
  );
}

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("PaginaPanel", () => {
  it("muestra el estado y la versión que entrega la API", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async (ruta: string) => {
        if (ruta === "/health") {
          return respuestaJson({
            status: "ok",
            app: "PrismaPME",
            version: "0.1.0",
            environment: "local",
          });
        }
        return respuestaJson({ name: "PrismaPME", version: "0.1.0", environment: "local" });
      }),
    );

    renderizar();

    expect(await screen.findByText("Operativo")).toBeInTheDocument();
    expect(screen.getAllByText("local").length).toBeGreaterThan(0);
    expect(screen.getAllByText("0.1.0").length).toBeGreaterThan(0);
  });

  it("muestra el error del backend con su referencia", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async (ruta: string) => {
        if (ruta === "/health") {
          return respuestaJson(
            { title: "Error interno", detail: "Falló algo.", request_id: "ref-9" },
            500,
          );
        }
        return respuestaJson({ name: "PrismaPME", version: "0.1.0", environment: "local" });
      }),
    );

    renderizar();

    expect(await screen.findByText("Error interno")).toBeInTheDocument();
    expect(screen.getByText(/ref-9/)).toBeInTheDocument();
  });
});
