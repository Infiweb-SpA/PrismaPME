import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { ProveedorEstablecimiento } from "../nucleo/contextoEstablecimiento";
import { PaginaPsicosocial } from "./PaginaPsicosocial";

const ESTABLECIMIENTO = {
  id: "est-1",
  nombre: "Liceo",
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
  run: "20600001-5",
  nombres: "Ana",
  apellidos: "Pérez",
  creado_en: "2026-12-14T11:00:00Z",
};
const RESUMEN = {
  id: "der-1",
  anio_escolar_id: "anio-1",
  estudiante_id: "estu-1",
  run: "20600001-5",
  nombres: "Ana",
  apellidos: "Pérez",
  curso_id: "curso-1",
  curso: "7° Básico A",
  estado: "PENDIENTE",
  creado_en: "2026-12-15T10:00:00Z",
  actualizado_en: "2026-12-15T10:00:00Z",
};
const DETALLE = {
  ...RESUMEN,
  motivo: "Seguimiento por ansiedad",
  ficha: {
    id: "ficha-1",
    antecedentes: "Antecedentes previos",
    observaciones: "Observación clínica",
    plan_intervencion: "Plan de acompañamiento",
    creado_en: "2026-12-15T10:05:00Z",
    actualizado_en: "2026-12-15T10:05:00Z",
  },
  seguimientos: [
    {
      id: "seg-1",
      fecha: "2026-06-01",
      descripcion: "Sesión inicial",
      creado_en: "2026-12-15T10:10:00Z",
    },
  ],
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
        <PaginaPsicosocial />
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

function base(ruta: string, estadoAnio = "ACTIVO"): Response | null {
  if (ruta === "/api/establecimientos") return json([ESTABLECIMIENTO]);
  if (ruta === "/api/establecimientos/est-1/anios") {
    return json([{ ...ANIO, estado: estadoAnio }]);
  }
  if (ruta.startsWith("/api/establecimientos/est-1/estudiantes?")) {
    return json([ESTUDIANTE]);
  }
  return null;
}

describe("PaginaPsicosocial", () => {
  it("lista derivaciones, filtra y muestra la ficha auditada", async () => {
    const espia = vi.fn(async (ruta: string) => {
      const fija = base(ruta);
      if (fija) return fija;
      if (ruta.startsWith("/api/establecimientos/est-1/derivaciones-psicosociales?")) {
        return ruta.includes("estado=CERRADA") ? json([]) : json([RESUMEN]);
      }
      if (ruta === "/api/establecimientos/est-1/derivaciones-psicosociales/der-1") {
        return json(DETALLE);
      }
      return json({}, 404);
    });
    vi.stubGlobal("fetch", espia);
    renderizar();
    const usuario = userEvent.setup();

    expect(await screen.findByText("7° Básico A")).toBeInTheDocument();
    await usuario.click(screen.getByRole("button", { name: /ver ficha/i }));

    expect(await screen.findByText(/Seguimiento por ansiedad/i)).toBeInTheDocument();
    expect(screen.getByLabelText("Antecedentes")).toHaveValue("Antecedentes previos");
    expect(screen.getByLabelText("Observaciones")).toHaveValue("Observación clínica");
    expect(screen.getByLabelText("Plan de intervención")).toHaveValue(
      "Plan de acompañamiento",
    );
    expect(screen.getByText("Sesión inicial")).toBeInTheDocument();
    expect(
      espia.mock.calls.some(
        ([ruta]) =>
          ruta === "/api/establecimientos/est-1/derivaciones-psicosociales/der-1",
      ),
    ).toBe(true);

    await usuario.selectOptions(screen.getByLabelText("Filtrar por estado"), "CERRADA");
    expect(
      await screen.findByText(/No hay derivaciones para los filtros seleccionados/i),
    ).toBeInTheDocument();
  });

  it("crea la derivación, cambia estado, guarda ficha y agrega seguimiento", async () => {
    let derivaciones: (typeof RESUMEN)[] = [];
    let detalle = {
      ...RESUMEN,
      motivo: "Motivo de prueba",
      ficha: null as typeof DETALLE.ficha | null,
      seguimientos: [] as typeof DETALLE.seguimientos,
    };
    const espia = vi.fn(async (ruta: string, opciones?: RequestInit) => {
      const fija = base(ruta);
      if (fija) return fija;
      if (
        ruta === "/api/establecimientos/est-1/derivaciones-psicosociales" &&
        opciones?.method === "POST"
      ) {
        const cuerpo = JSON.parse(String(opciones.body));
        derivaciones = [RESUMEN];
        detalle = { ...detalle, motivo: cuerpo.motivo };
        return json(RESUMEN, 201);
      }
      if (
        ruta === "/api/establecimientos/est-1/derivaciones-psicosociales/der-1" &&
        opciones?.method === "PATCH"
      ) {
        const cuerpo = JSON.parse(String(opciones.body));
        detalle = { ...detalle, estado: cuerpo.estado };
        derivaciones = [{ ...RESUMEN, estado: cuerpo.estado }];
        return json({ ...RESUMEN, estado: cuerpo.estado });
      }
      if (
        ruta === "/api/establecimientos/est-1/derivaciones-psicosociales/der-1/ficha" &&
        opciones?.method === "PUT"
      ) {
        const cuerpo = JSON.parse(String(opciones.body));
        detalle = {
          ...detalle,
          ficha: {
            id: "ficha-1",
            ...cuerpo,
            creado_en: "2026-12-15T10:05:00Z",
            actualizado_en: "2026-12-15T10:06:00Z",
          },
        };
        return json(detalle.ficha);
      }
      if (
        ruta ===
          "/api/establecimientos/est-1/derivaciones-psicosociales/der-1/seguimientos" &&
        opciones?.method === "POST"
      ) {
        const cuerpo = JSON.parse(String(opciones.body));
        const seguimiento = {
          id: "seg-nuevo",
          fecha: cuerpo.fecha ?? "2026-12-15",
          descripcion: cuerpo.descripcion,
          creado_en: "2026-12-15T10:15:00Z",
        };
        detalle = { ...detalle, seguimientos: [seguimiento] };
        return json(seguimiento, 201);
      }
      if (ruta.startsWith("/api/establecimientos/est-1/derivaciones-psicosociales?")) {
        return json(derivaciones);
      }
      if (ruta === "/api/establecimientos/est-1/derivaciones-psicosociales/der-1") {
        return json(detalle);
      }
      return json({}, 404);
    });
    vi.stubGlobal("fetch", espia);
    renderizar();
    const usuario = userEvent.setup();

    expect(
      await screen.findByText(/No hay derivaciones para los filtros seleccionados/i),
    ).toBeInTheDocument();
    await waitFor(() =>
      expect(
        screen.getByRole("button", { name: /crear derivación/i }),
      ).not.toBeDisabled(),
    );
    await usuario.type(
      screen.getByLabelText(/motivo de la derivación/i),
      "Motivo de prueba",
    );
    await usuario.click(screen.getByRole("button", { name: /crear derivación/i }));

    expect(await screen.findByText(/Motivo de prueba/i)).toBeInTheDocument();
    const llamadaCrear = espia.mock.calls.find(
      ([ruta, opciones]) =>
        ruta === "/api/establecimientos/est-1/derivaciones-psicosociales" &&
        opciones?.method === "POST",
    );
    expect(JSON.parse(String(llamadaCrear?.[1]?.body))).toEqual({
      anio_escolar_id: "anio-1",
      estudiante_id: "estu-1",
      motivo: "Motivo de prueba",
    });

    const selectorEstado = await screen.findByLabelText("Estado de la derivación");
    await waitFor(() => expect(selectorEstado).toBeEnabled());
    await usuario.selectOptions(selectorEstado, "EN_SEGUIMIENTO");
    await waitFor(() => expect(selectorEstado).toHaveValue("EN_SEGUIMIENTO"));
    const llamadaEstado = espia.mock.calls.find(
      ([ruta, opciones]) =>
        ruta === "/api/establecimientos/est-1/derivaciones-psicosociales/der-1" &&
        opciones?.method === "PATCH",
    );
    expect(JSON.parse(String(llamadaEstado?.[1]?.body))).toEqual({
      estado: "EN_SEGUIMIENTO",
    });

    await usuario.type(screen.getByLabelText("Antecedentes"), "Antecedentes nuevos");
    await usuario.type(screen.getByLabelText("Observaciones"), "Observación nueva");
    await usuario.type(screen.getByLabelText("Plan de intervención"), "Plan nuevo");
    await usuario.click(screen.getByRole("button", { name: /guardar ficha/i }));
    await waitFor(() =>
      expect(
        espia.mock.calls.some(
          ([ruta, opciones]) =>
            ruta ===
              "/api/establecimientos/est-1/derivaciones-psicosociales/der-1/ficha" &&
            opciones?.method === "PUT",
        ),
      ).toBe(true),
    );
    const llamadaFicha = espia.mock.calls.find(
      ([ruta, opciones]) =>
        ruta ===
          "/api/establecimientos/est-1/derivaciones-psicosociales/der-1/ficha" &&
        opciones?.method === "PUT",
    );
    expect(JSON.parse(String(llamadaFicha?.[1]?.body))).toEqual({
      antecedentes: "Antecedentes nuevos",
      observaciones: "Observación nueva",
      plan_intervencion: "Plan nuevo",
    });

    await usuario.type(screen.getByLabelText("Fecha del seguimiento"), "2026-06-10");
    await usuario.type(
      screen.getByLabelText("Descripción del seguimiento"),
      "Sesión de seguimiento",
    );
    await usuario.click(screen.getByRole("button", { name: /agregar seguimiento/i }));
    expect(await screen.findByText("Sesión de seguimiento")).toBeInTheDocument();
    const llamadaSeguimiento = espia.mock.calls.find(
      ([ruta, opciones]) =>
        ruta ===
          "/api/establecimientos/est-1/derivaciones-psicosociales/der-1/seguimientos" &&
        opciones?.method === "POST",
    );
    expect(JSON.parse(String(llamadaSeguimiento?.[1]?.body))).toEqual({
      fecha: "2026-06-10",
      descripcion: "Sesión de seguimiento",
    });
  });

  it("muestra el año cerrado en solo lectura pero permite consultar", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async (ruta: string) => {
        const fija = base(ruta, "CERRADO");
        if (fija) return fija;
        if (ruta.startsWith("/api/establecimientos/est-1/derivaciones-psicosociales?")) {
          return json([RESUMEN]);
        }
        if (ruta === "/api/establecimientos/est-1/derivaciones-psicosociales/der-1") {
          return json(DETALLE);
        }
        return json({}, 404);
      }),
    );
    renderizar();
    const usuario = userEvent.setup();

    expect(
      await screen.findByText(/la ficha y los seguimientos son de solo lectura/i),
    ).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /crear derivación/i })).toBeDisabled();
    await usuario.click(screen.getByRole("button", { name: /ver ficha/i }));
    expect(await screen.findByText(/Seguimiento por ansiedad/i)).toBeInTheDocument();
    expect(screen.getByLabelText("Estado de la derivación")).toBeDisabled();
    expect(screen.getByLabelText("Antecedentes")).toBeDisabled();
    expect(screen.getByRole("button", { name: /guardar ficha/i })).toBeDisabled();
    expect(
      screen.getByRole("button", { name: /agregar seguimiento/i }),
    ).toBeDisabled();
  });
});
