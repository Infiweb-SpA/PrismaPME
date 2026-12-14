import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { ProveedorEstablecimiento } from "../nucleo/contextoEstablecimiento";
import { PaginaEstudiantes } from "./PaginaEstudiantes";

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

const ESTUDIANTE = {
  id: "est-1",
  anio_escolar_id: "anio-1",
  curso_id: "curso-1",
  run: "20000001-5",
  nombres: "Ana",
  apellidos: "Pérez",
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
        <PaginaEstudiantes />
      </ProveedorEstablecimiento>
    </QueryClientProvider>,
  );
}

function base(ruta: string, estudiantes: unknown[]) {
  if (ruta === "/api/establecimientos") return json([ESTABLECIMIENTO]);
  if (ruta === "/api/establecimientos/est-1/anios") return json([ANIO]);
  if (ruta.startsWith("/api/establecimientos/est-1/cursos")) return json([CURSO]);
  if (ruta.startsWith("/api/establecimientos/est-1/estudiantes")) {
    return json(estudiantes);
  }
  return json({}, 404);
}

beforeEach(() => {
  localStorage.clear();
});

afterEach(() => {
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
});

describe("PaginaEstudiantes", () => {
  it("lista la nómina con el nombre del curso", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async (ruta: string) => base(ruta, [ESTUDIANTE])),
    );

    renderizar();

    expect(await screen.findByText("Pérez, Ana")).toBeInTheDocument();
    expect(screen.getAllByText("1° Medio A").length).toBeGreaterThan(0);
    expect(screen.getByText("20000001-5")).toBeInTheDocument();
  });

  it("agrega un estudiante al curso seleccionado", async () => {
    const estudiantes: unknown[] = [];
    const espia = vi.fn(async (ruta: string, opciones?: RequestInit) => {
      if (
        ruta === "/api/establecimientos/est-1/estudiantes" &&
        opciones?.method === "POST"
      ) {
        const creado = {
          ...ESTUDIANTE,
          id: "est-2",
          run: "20000002-3",
          nombres: "Bruno",
          apellidos: "Soto",
        };
        estudiantes.push(creado);
        return json(creado, 201);
      }
      if (ruta.startsWith("/api/establecimientos/est-1/estudiantes")) {
        return json(estudiantes);
      }
      return base(ruta, estudiantes);
    });
    vi.stubGlobal("fetch", espia);
    renderizar();
    const usuario = userEvent.setup();

    await screen.findByText(/todavía no hay estudiantes/i);
    await usuario.type(screen.getByLabelText("RUN"), "20000002-3");
    await usuario.type(screen.getByLabelText("Nombres"), "Bruno");
    await usuario.type(screen.getByLabelText("Apellidos"), "Soto");
    await usuario.click(screen.getByRole("button", { name: /agregar estudiante/i }));

    expect(await screen.findByText("Soto, Bruno")).toBeInTheDocument();
    const llamada = espia.mock.calls.find(
      ([ruta, opciones]) =>
        ruta === "/api/establecimientos/est-1/estudiantes" &&
        opciones?.method === "POST",
    );
    expect(JSON.parse(String(llamada?.[1]?.body))).toEqual({
      anio_escolar_id: "anio-1",
      curso_id: "curso-1",
      run: "20000002-3",
      nombres: "Bruno",
      apellidos: "Soto",
    });
  });

  it("edita y elimina un estudiante", async () => {
    const estudiantes = [{ ...ESTUDIANTE }];
    const espia = vi.fn(async (ruta: string, opciones?: RequestInit) => {
      if (
        ruta === "/api/establecimientos/est-1/estudiantes/est-1" &&
        opciones?.method === "PATCH"
      ) {
        estudiantes[0] = { ...ESTUDIANTE, nombres: "Ana María" };
        return json(estudiantes[0]);
      }
      if (
        ruta === "/api/establecimientos/est-1/estudiantes/est-1" &&
        opciones?.method === "DELETE"
      ) {
        estudiantes.length = 0;
        return new Response(null, { status: 204 });
      }
      if (ruta.startsWith("/api/establecimientos/est-1/estudiantes")) {
        return json(estudiantes);
      }
      return base(ruta, estudiantes);
    });
    vi.stubGlobal("fetch", espia);
    vi.spyOn(window, "confirm").mockReturnValue(true);
    renderizar();
    const usuario = userEvent.setup();

    await screen.findByText("Pérez, Ana");
    await usuario.click(screen.getByRole("button", { name: /editar/i }));
    const campo = screen.getByLabelText(/nombres de ana pérez/i);
    await usuario.clear(campo);
    await usuario.type(campo, "Ana María");
    await usuario.click(screen.getByRole("button", { name: /guardar/i }));

    expect(await screen.findByText("Pérez, Ana María")).toBeInTheDocument();

    await usuario.click(screen.getByRole("button", { name: /eliminar/i }));
    await waitFor(() => {
      expect(screen.getByText(/todavía no hay estudiantes/i)).toBeInTheDocument();
    });
  });
});
