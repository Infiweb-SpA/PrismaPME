import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { ProveedorEstablecimiento } from "../nucleo/contextoEstablecimiento";
import { PaginaApoderados } from "./PaginaApoderados";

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

const ESTUDIANTE = {
  id: "estu-1",
  anio_escolar_id: "anio-1",
  curso_id: "curso-1",
  run: "20000001-5",
  nombres: "Ana",
  apellidos: "Pérez",
  creado_en: "2026-12-14T12:00:00Z",
};

const APODERADO = {
  id: "apo-1",
  run: "30000001-8",
  nombres: "María",
  apellidos: "González",
  correo: null,
  telefono: null,
  creado_en: "2026-12-14T12:30:00Z",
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
        <PaginaApoderados />
      </ProveedorEstablecimiento>
    </QueryClientProvider>,
  );
}

beforeEach(() => {
  localStorage.clear();
});

afterEach(() => {
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
});

describe("PaginaApoderados", () => {
  it("crea un apoderado y lo muestra en la lista", async () => {
    const apoderados: unknown[] = [];
    const espia = vi.fn(async (ruta: string, opciones?: RequestInit) => {
      if (ruta === "/api/establecimientos") return json([ESTABLECIMIENTO]);
      if (ruta === "/api/establecimientos/est-1/apoderados") {
        if (opciones?.method === "POST") {
          const creado = { ...APODERADO, id: "apo-2" };
          apoderados.push(creado);
          return json(creado, 201);
        }
        return json(apoderados);
      }
      if (ruta.startsWith("/api/establecimientos/est-1/anios")) return json([ANIO]);
      if (ruta.startsWith("/api/establecimientos/est-1/estudiantes?")) {
        return json([ESTUDIANTE]);
      }
      if (ruta === "/api/establecimientos/est-1/estudiantes/estu-1/apoderados") {
        return json([]);
      }
      return json({}, 404);
    });
    vi.stubGlobal("fetch", espia);
    renderizar();
    const usuario = userEvent.setup();

    await screen.findByText(/todavía no hay apoderados/i);
    await usuario.type(screen.getByLabelText("RUN"), "30000001-8");
    await usuario.type(screen.getByLabelText("Nombres"), "María");
    await usuario.type(screen.getByLabelText("Apellidos"), "González");
    await usuario.click(screen.getByRole("button", { name: /agregar apoderado/i }));

    expect(await screen.findByText("González, María")).toBeInTheDocument();
    const llamada = espia.mock.calls.find(
      ([ruta, opciones]) =>
        ruta === "/api/establecimientos/est-1/apoderados" &&
        opciones?.method === "POST",
    );
    expect(JSON.parse(String(llamada?.[1]?.body))).toEqual({
      run: "30000001-8",
      nombres: "María",
      apellidos: "González",
    });
  });

  it("vincula un apoderado como titular y lo desvincula", async () => {
    const vinculos: unknown[] = [];
    const espia = vi.fn(async (ruta: string, opciones?: RequestInit) => {
      if (ruta === "/api/establecimientos") return json([ESTABLECIMIENTO]);
      if (ruta === "/api/establecimientos/est-1/apoderados") {
        return json([APODERADO]);
      }
      if (ruta.startsWith("/api/establecimientos/est-1/anios")) return json([ANIO]);
      if (ruta.startsWith("/api/establecimientos/est-1/estudiantes?")) {
        return json([ESTUDIANTE]);
      }
      if (ruta === "/api/establecimientos/est-1/estudiantes/estu-1/apoderados") {
        if (opciones?.method === "POST") {
          const creado = {
            apoderado_id: "apo-1",
            run: "30000001-8",
            nombres: "María",
            apellidos: "González",
            correo: null,
            telefono: null,
            parentesco: "Madre",
            es_titular: true,
          };
          vinculos.push(creado);
          return json(creado, 201);
        }
        return json(vinculos);
      }
      if (
        ruta === "/api/establecimientos/est-1/estudiantes/estu-1/apoderados/apo-1" &&
        opciones?.method === "DELETE"
      ) {
        vinculos.length = 0;
        return new Response(null, { status: 204 });
      }
      return json({}, 404);
    });
    vi.stubGlobal("fetch", espia);
    renderizar();
    const usuario = userEvent.setup();

    expect(
      await screen.findByText(/este estudiante no tiene apoderados/i),
    ).toBeInTheDocument();
    await usuario.type(screen.getByLabelText("Parentesco"), "Madre");
    await usuario.click(screen.getByLabelText("Es titular"));
    await usuario.click(screen.getByRole("button", { name: /^vincular$/i }));

    expect(await screen.findByText("Titular")).toBeInTheDocument();
    const llamada = espia.mock.calls.find(
      ([ruta, opciones]) =>
        ruta === "/api/establecimientos/est-1/estudiantes/estu-1/apoderados" &&
        opciones?.method === "POST",
    );
    expect(JSON.parse(String(llamada?.[1]?.body))).toEqual({
      apoderado_id: "apo-1",
      parentesco: "Madre",
      es_titular: true,
    });

    await usuario.click(screen.getByRole("button", { name: /desvincular/i }));
    await waitFor(() => {
      expect(screen.getByText(/este estudiante no tiene apoderados/i)).toBeInTheDocument();
    });
  });

  it("edita y elimina un apoderado", async () => {
    const apoderados = [{ ...APODERADO }];
    const espia = vi.fn(async (ruta: string, opciones?: RequestInit) => {
      if (ruta === "/api/establecimientos") return json([ESTABLECIMIENTO]);
      if (ruta === "/api/establecimientos/est-1/apoderados/apo-1") {
        if (opciones?.method === "PATCH") {
          apoderados[0] = { ...APODERADO, apellidos: "González Rojas" };
          return json(apoderados[0]);
        }
        if (opciones?.method === "DELETE") {
          apoderados.length = 0;
          return new Response(null, { status: 204 });
        }
      }
      if (ruta === "/api/establecimientos/est-1/apoderados") return json(apoderados);
      if (ruta.startsWith("/api/establecimientos/est-1/anios")) return json([ANIO]);
      if (ruta.startsWith("/api/establecimientos/est-1/estudiantes?")) {
        return json([ESTUDIANTE]);
      }
      if (ruta === "/api/establecimientos/est-1/estudiantes/estu-1/apoderados") {
        return json([]);
      }
      return json({}, 404);
    });
    vi.stubGlobal("fetch", espia);
    vi.spyOn(window, "confirm").mockReturnValue(true);
    renderizar();
    const usuario = userEvent.setup();

    await screen.findByText("González, María");
    await usuario.click(screen.getByRole("button", { name: /editar/i }));
    const apellidos = screen.getByLabelText("Apellidos");
    await usuario.clear(apellidos);
    await usuario.type(apellidos, "González Rojas");
    await usuario.click(screen.getByRole("button", { name: /guardar cambios/i }));

    expect(await screen.findByText("González Rojas, María")).toBeInTheDocument();

    await usuario.click(screen.getByRole("button", { name: /eliminar/i }));
    await waitFor(() => {
      expect(screen.getByText(/todavía no hay apoderados/i)).toBeInTheDocument();
    });
  });
});
