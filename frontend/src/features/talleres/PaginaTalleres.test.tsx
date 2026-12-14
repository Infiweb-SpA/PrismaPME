import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { ProveedorEstablecimiento } from "../nucleo/contextoEstablecimiento";
import { PaginaTalleres } from "./PaginaTalleres";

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

const ACCION = {
  id: "acc-1",
  anio_escolar_id: "anio-1",
  codigo_estandar: "8.2",
  nombre: "Taller de convivencia",
  descripcion: "",
  meta: "Meta",
  responsable: "UTP",
  fecha_inicio: null,
  fecha_fin: null,
  presupuesto_clp: 0,
  requiere_evidencia: false,
  creado_en: "2026-12-14T12:00:00Z",
};

const TALLER = {
  id: "taller-1",
  anio_escolar_id: "anio-1",
  accion_pme_id: "acc-1",
  codigo_estandar: "8.2",
  tipo: "TALLER",
  nombre: "Taller de teatro",
  descripcion: "Encuentros semanales",
  fecha_inicio: "2026-04-01",
  fecha_fin: "2026-06-30",
  lugar: "Sala de artes",
  responsable: "Profesora",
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
        <PaginaTalleres />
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

function base(ruta: string): Response | null {
  if (ruta === "/api/establecimientos") return json([ESTABLECIMIENTO]);
  if (ruta === "/api/establecimientos/est-1/anios") return json([ANIO]);
  if (ruta.startsWith("/api/establecimientos/est-1/pme/acciones")) {
    return json([ACCION]);
  }
  return null;
}

describe("PaginaTalleres", () => {
  it("lista talleres y salidas con su acción", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async (ruta: string) => {
        const fija = base(ruta);
        if (fija) return fija;
        if (ruta.startsWith("/api/establecimientos/est-1/talleres?")) {
          return json([TALLER]);
        }
        return json({}, 404);
      }),
    );
    renderizar();

    expect(await screen.findByText("Taller de teatro")).toBeInTheDocument();
    expect(screen.getAllByText("Taller").length).toBeGreaterThan(0);
    expect(screen.getAllByText("8.2").length).toBeGreaterThan(0);
    expect(screen.getByText(/Sala de artes/)).toBeInTheDocument();
  });

  it("crea un taller vinculado a la acción seleccionada", async () => {
    const talleres: unknown[] = [];
    const espia = vi.fn(async (ruta: string, opciones?: RequestInit) => {
      const fija = base(ruta);
      if (fija) return fija;
      if (
        ruta === "/api/establecimientos/est-1/talleres" &&
        opciones?.method === "POST"
      ) {
        const creado = { ...TALLER, id: "taller-2", tipo: "SALIDA", nombre: "Salida al museo" };
        talleres.push(creado);
        return json(creado, 201);
      }
      if (ruta.startsWith("/api/establecimientos/est-1/talleres?")) {
        return json(talleres);
      }
      return json({}, 404);
    });
    vi.stubGlobal("fetch", espia);
    renderizar();
    const usuario = userEvent.setup();

    await screen.findByText(/todavía no hay talleres/i);
    await usuario.selectOptions(screen.getByLabelText("Tipo"), "SALIDA");
    await usuario.type(screen.getByLabelText("Nombre"), "Salida al museo");
    await usuario.click(screen.getByRole("button", { name: /crear taller o salida/i }));

    expect(await screen.findByText("Salida al museo")).toBeInTheDocument();
    const llamada = espia.mock.calls.find(
      ([ruta, opciones]) =>
        ruta === "/api/establecimientos/est-1/talleres" &&
        opciones?.method === "POST",
    );
    expect(JSON.parse(String(llamada?.[1]?.body))).toEqual({
      anio_escolar_id: "anio-1",
      accion_pme_id: "acc-1",
      tipo: "SALIDA",
      nombre: "Salida al museo",
      descripcion: "",
      fecha_inicio: null,
      fecha_fin: null,
      lugar: "",
      responsable: "",
    });
  });

  it("edita y elimina un taller", async () => {
    const talleres = [{ ...TALLER }];
    vi.stubGlobal(
      "fetch",
      vi.fn(async (ruta: string, opciones?: RequestInit) => {
        const fija = base(ruta);
        if (fija) return fija;
        if (ruta === "/api/establecimientos/est-1/talleres/taller-1") {
          if (opciones?.method === "PATCH") {
            talleres[0] = { ...TALLER, lugar: "Auditorio" };
            return json(talleres[0]);
          }
          if (opciones?.method === "DELETE") {
            talleres.length = 0;
            return new Response(null, { status: 204 });
          }
        }
        if (ruta.startsWith("/api/establecimientos/est-1/talleres?")) {
          return json(talleres);
        }
        return json({}, 404);
      }),
    );
    vi.spyOn(window, "confirm").mockReturnValue(true);
    renderizar();
    const usuario = userEvent.setup();

    await screen.findByText("Taller de teatro");
    await usuario.click(screen.getByRole("button", { name: /editar/i }));
    const lugar = screen.getByLabelText(/lugar/i);
    await usuario.type(lugar, "Auditorio");
    await usuario.click(screen.getByRole("button", { name: /guardar cambios/i }));

    expect(await screen.findByText(/Auditorio/)).toBeInTheDocument();

    await usuario.click(screen.getByRole("button", { name: /eliminar/i }));
    await waitFor(() => {
      expect(screen.getByText(/todavía no hay talleres/i)).toBeInTheDocument();
    });
  });
});
