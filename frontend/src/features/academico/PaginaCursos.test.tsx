import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { ProveedorEstablecimiento } from "../nucleo/contextoEstablecimiento";
import { PaginaCursos } from "./PaginaCursos";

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

const CURSO = {
  id: "curso-1",
  anio_escolar_id: "anio-1",
  nombre: "1° Medio A",
  nivel: "1° Medio",
  creado_en: "2026-12-14T11:00:00Z",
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
        <PaginaCursos />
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

describe("PaginaCursos", () => {
  it("lista los cursos del año activo", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async (ruta: string) => {
        if (ruta === "/api/establecimientos") return json([ESTABLECIMIENTO]);
        if (ruta === "/api/establecimientos/est-1/anios") return json([ANIO]);
        if (ruta.startsWith("/api/establecimientos/est-1/cursos")) {
          return json([CURSO]);
        }
        return json({}, 404);
      }),
    );

    renderizar();

    expect(await screen.findByText("1° Medio A")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /editar/i })).toBeInTheDocument();
  });

  it("crea un curso en el año seleccionado", async () => {
    const cursos: unknown[] = [];
    const espia = vi.fn(async (ruta: string, opciones?: RequestInit) => {
      if (ruta === "/api/establecimientos") return json([ESTABLECIMIENTO]);
      if (ruta === "/api/establecimientos/est-1/anios") return json([ANIO]);
      if (ruta.startsWith("/api/establecimientos/est-1/cursos")) {
        if (opciones?.method === "POST") {
          const creado = { ...CURSO, id: "curso-2", nombre: "2° Medio A", nivel: "2° Medio" };
          cursos.push(creado);
          return json(creado, 201);
        }
        return json(cursos);
      }
      return json({}, 404);
    });
    vi.stubGlobal("fetch", espia);
    renderizar();
    const usuario = userEvent.setup();

    await screen.findByText(/todavía no hay cursos/i);
    await usuario.type(screen.getByLabelText(/nombre/i), "2° Medio A");
    await usuario.type(screen.getByLabelText(/nivel/i), "2° Medio");
    await usuario.click(screen.getByRole("button", { name: /crear curso/i }));

    expect(await screen.findByText("2° Medio A")).toBeInTheDocument();
    const llamada = espia.mock.calls.find(
      ([ruta, opciones]) =>
        ruta === "/api/establecimientos/est-1/cursos" &&
        opciones?.method === "POST",
    );
    expect(JSON.parse(String(llamada?.[1]?.body))).toEqual({
      anio_escolar_id: "anio-1",
      nombre: "2° Medio A",
      nivel: "2° Medio",
    });
  });

  it("edita y elimina un curso", async () => {
    const cursos = [CURSO];
    const espia = vi.fn(async (ruta: string, opciones?: RequestInit) => {
      if (ruta === "/api/establecimientos") return json([ESTABLECIMIENTO]);
      if (ruta === "/api/establecimientos/est-1/anios") return json([ANIO]);
      if (ruta === "/api/establecimientos/est-1/cursos/curso-1" && opciones?.method === "PATCH") {
        cursos[0] = { ...CURSO, nombre: "1° Medio A (bis)" };
        return json(cursos[0]);
      }
      if (ruta === "/api/establecimientos/est-1/cursos/curso-1" && opciones?.method === "DELETE") {
        cursos.length = 0;
        return new Response(null, { status: 204 });
      }
      if (ruta.startsWith("/api/establecimientos/est-1/cursos")) {
        return json(cursos);
      }
      return json({}, 404);
    });
    vi.stubGlobal("fetch", espia);
    vi.spyOn(window, "confirm").mockReturnValue(true);
    renderizar();
    const usuario = userEvent.setup();

    await screen.findByText("1° Medio A");
    await usuario.click(screen.getByRole("button", { name: /editar/i }));
    const campo = screen.getByLabelText(/nombre de 1° medio a/i);
    await usuario.clear(campo);
    await usuario.type(campo, "1° Medio A (bis)");
    await usuario.click(screen.getByRole("button", { name: /guardar/i }));

    expect(await screen.findByText("1° Medio A (bis)")).toBeInTheDocument();

    await usuario.click(screen.getByRole("button", { name: /eliminar/i }));
    await waitFor(() => {
      expect(screen.getByText(/todavía no hay cursos/i)).toBeInTheDocument();
    });
  });
});
