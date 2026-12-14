import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { ProveedorEstablecimiento } from "../nucleo/contextoEstablecimiento";
import { PaginaAcciones } from "./PaginaAcciones";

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

const SELECCION = {
  anio_escolar_id: "anio-1",
  pme_anual_id: "pme-1",
  total: 1,
  estandares: [
    {
      codigo: "8.2",
      enunciado: "El equipo promueve la diversidad y la equidad de género.",
      fuente_pagina: 85,
      subdimension: "Convivencia",
      dimension: "Formación y convivencia",
    },
  ],
};

const ACCION = {
  id: "acc-1",
  anio_escolar_id: "anio-1",
  codigo_estandar: "8.2",
  nombre: "Taller de convivencia",
  descripcion: "Jornadas con estudiantes",
  meta: "Reducir medidas disciplinarias en 30%",
  responsable: "Encargada de convivencia",
  fecha_inicio: "2026-03-15",
  fecha_fin: "2026-10-30",
  presupuesto_clp: 250000,
  requiere_evidencia: true,
  creado_en: "2026-12-14T13:00:00Z",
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
        <PaginaAcciones />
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

describe("PaginaAcciones", () => {
  it("lista las acciones del año con su estándar y presupuesto", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async (ruta: string) => {
        if (ruta === "/api/establecimientos") return json([ESTABLECIMIENTO]);
        if (ruta === "/api/establecimientos/est-1/anios") return json([ANIO]);
        if (ruta.startsWith("/api/establecimientos/est-1/pme?")) return json(SELECCION);
        if (ruta.startsWith("/api/establecimientos/est-1/pme/acciones?")) {
          return json([ACCION]);
        }
        return json({}, 404);
      }),
    );
    renderizar();

    expect(await screen.findByText("Taller de convivencia")).toBeInTheDocument();
    expect(screen.getByText("Encargada de convivencia")).toBeInTheDocument();
    expect(screen.getByText("Evidencia")).toBeInTheDocument();
    expect(screen.getByText(/250\.000/)).toBeInTheDocument();
  });

  it("crea una acción vinculada al estándar seleccionado", async () => {
    const acciones: unknown[] = [];
    const espia = vi.fn(async (ruta: string, opciones?: RequestInit) => {
      if (ruta === "/api/establecimientos") return json([ESTABLECIMIENTO]);
      if (ruta === "/api/establecimientos/est-1/anios") return json([ANIO]);
      if (ruta.startsWith("/api/establecimientos/est-1/pme?")) return json(SELECCION);
      if (ruta === "/api/establecimientos/est-1/pme/acciones") {
        if (opciones?.method === "POST") {
          const creada = { ...ACCION, id: "acc-2", nombre: "Feria de diversidad" };
          acciones.push(creada);
          return json(creada, 201);
        }
        return json(acciones);
      }
      if (ruta.startsWith("/api/establecimientos/est-1/pme/acciones?")) {
        return json(acciones);
      }
      return json({}, 404);
    });
    vi.stubGlobal("fetch", espia);
    renderizar();
    const usuario = userEvent.setup();

    await screen.findByText(/todavía no hay acciones/i);
    await usuario.type(screen.getByLabelText("Nombre"), "Feria de diversidad");
    await usuario.type(screen.getByLabelText("Meta"), "Participación de 80% de los cursos");
    await usuario.type(screen.getByLabelText("Responsable"), "UTP");
    await usuario.type(screen.getByLabelText(/presupuesto/i), "120000");
    await usuario.click(screen.getByLabelText(/requiere evidencia/i));
    await usuario.click(screen.getByRole("button", { name: /crear acción/i }));

    expect(await screen.findByText("Feria de diversidad")).toBeInTheDocument();
    const llamada = espia.mock.calls.find(
      ([ruta, opciones]) =>
        ruta === "/api/establecimientos/est-1/pme/acciones" &&
        opciones?.method === "POST",
    );
    expect(JSON.parse(String(llamada?.[1]?.body))).toEqual({
      anio_escolar_id: "anio-1",
      codigo_estandar: "8.2",
      nombre: "Feria de diversidad",
      descripcion: "",
      meta: "Participación de 80% de los cursos",
      responsable: "UTP",
      fecha_inicio: null,
      fecha_fin: null,
      presupuesto_clp: 120000,
      requiere_evidencia: true,
    });
  });

  it("edita y elimina una acción", async () => {
    const acciones = [{ ...ACCION }];
    const espia = vi.fn(async (ruta: string, opciones?: RequestInit) => {
      if (ruta === "/api/establecimientos") return json([ESTABLECIMIENTO]);
      if (ruta === "/api/establecimientos/est-1/anios") return json([ANIO]);
      if (ruta.startsWith("/api/establecimientos/est-1/pme?")) return json(SELECCION);
      if (ruta === "/api/establecimientos/est-1/pme/acciones/acc-1") {
        if (opciones?.method === "PATCH") {
          acciones[0] = { ...ACCION, responsable: "Dirección" };
          return json(acciones[0]);
        }
        if (opciones?.method === "DELETE") {
          acciones.length = 0;
          return new Response(null, { status: 204 });
        }
      }
      if (ruta.startsWith("/api/establecimientos/est-1/pme/acciones?")) {
        return json(acciones);
      }
      return json({}, 404);
    });
    vi.stubGlobal("fetch", espia);
    vi.spyOn(window, "confirm").mockReturnValue(true);
    renderizar();
    const usuario = userEvent.setup();

    await screen.findByText("Taller de convivencia");
    await usuario.click(screen.getByRole("button", { name: /editar/i }));
    const responsable = screen.getByLabelText("Responsable");
    await usuario.clear(responsable);
    await usuario.type(responsable, "Dirección");
    await usuario.click(screen.getByRole("button", { name: /guardar cambios/i }));

    expect(await screen.findByText("Dirección")).toBeInTheDocument();

    await usuario.click(screen.getByRole("button", { name: /eliminar/i }));
    await waitFor(() => {
      expect(screen.getByText(/todavía no hay acciones/i)).toBeInTheDocument();
    });
  });
});
