import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { afterEach, describe, expect, it, vi } from "vitest";

import { PaginaPublica } from "./PaginaPublica";

const ACTIVIDAD = {
  titulo: "Salida al museo",
  tipo: "SALIDA",
  establecimiento: "Liceo Bicentenario",
  expira_en: "2026-12-14T13:30:00Z",
  alcance_firma:
    "Tu firma queda registrada como evidencia interna: quién firmó, cuándo y desde qué dispositivo. No es una firma electrónica avanzada con validez legal externa.",
};

const COMPROBANTE = {
  id: "ev-1",
  hash_sha256: "f".repeat(64),
  metodo: "ENLACE",
  firmado_en: "2026-12-14T12:10:00Z",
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
      <MemoryRouter initialEntries={["/p/tok-123"]}>
        <Routes>
          <Route path="/p/:token" element={<PaginaPublica />} />
        </Routes>
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("PaginaPublica", () => {
  it("muestra la actividad y permite firmar", async () => {
    const espia = vi.fn(async (ruta: string, opciones?: RequestInit) => {
      if (ruta === "/api/publico/tok-123") return json(ACTIVIDAD);
      if (ruta === "/api/publico/tok-123/registros" && opciones?.method === "POST") {
        return json(
          {
            id: "r-1",
            run: "12345678-5",
            nombre: "Ana Pérez",
            creado_en: "2026-12-14T12:10:00Z",
            evidencia: COMPROBANTE,
          },
          201,
        );
      }
      return json({}, 404);
    });
    vi.stubGlobal("fetch", espia);
    renderizar();
    const usuario = userEvent.setup();

    expect(await screen.findByText("Salida al museo")).toBeInTheDocument();
    expect(screen.getByText(/evidencia interna/i)).toBeInTheDocument();
    await usuario.type(screen.getByLabelText("RUN"), "12345678-5");
    await usuario.type(screen.getByLabelText("Nombre completo"), "Ana Pérez");
    await usuario.click(screen.getByRole("button", { name: /firmar asistencia/i }));

    expect(await screen.findByText(/registro completado/i)).toBeInTheDocument();
    expect(screen.getByText(COMPROBANTE.hash_sha256)).toBeInTheDocument();
    expect(screen.getByText(/guarda estos datos/i)).toBeInTheDocument();
    expect(
      screen.getByRole("link", { name: /ver este comprobante/i }),
    ).toHaveAttribute("href", "/v/ev-1");
    const llamada = espia.mock.calls.find(
      ([ruta, opciones]) =>
        ruta === "/api/publico/tok-123/registros" && opciones?.method === "POST",
    );
    expect(JSON.parse(String(llamada?.[1]?.body))).toEqual({
      run: "12345678-5",
      nombre: "Ana Pérez",
    });
  });

  it("muestra el error cuando el enlace está cerrado", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async () =>
        json(
          {
            title: "Conflicto",
            detail: "La actividad ya fue cerrada por el responsable.",
            status: 409,
          },
          409,
        ),
      ),
    );

    renderizar();

    expect(await screen.findByText("Enlace no disponible")).toBeInTheDocument();
    expect(screen.getByRole("alert")).toHaveTextContent(/ya fue cerrada/i);
  });

  it("muestra un error de RUN inválido del servidor", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async (_ruta: string, opciones?: RequestInit) => {
        if (opciones?.method === "POST") {
          return json(
            {
              title: "Solicitud inválida",
              detail: "El RUN no es válido: revisa el dígito verificador.",
              status: 422,
            },
            422,
          );
        }
        return json(ACTIVIDAD);
      }),
    );
    renderizar();
    const usuario = userEvent.setup();

    await screen.findByText("Salida al museo");
    await usuario.type(screen.getByLabelText("RUN"), "12.345.678-9");
    await usuario.type(screen.getByLabelText("Nombre completo"), "Ana Pérez");
    await usuario.click(screen.getByRole("button", { name: /firmar asistencia/i }));

    expect(await screen.findByRole("alert")).toHaveTextContent(/RUN no es válido/i);
  });
});
