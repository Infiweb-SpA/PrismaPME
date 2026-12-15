import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { ProveedorEstablecimiento } from "../nucleo/contextoEstablecimiento";
import { PaginaAlertas } from "./PaginaAlertas";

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
const CURSO = {
  id: "curso-1",
  anio_escolar_id: "anio-1",
  nombre: "5° Básico A",
  nivel: "5° Básico",
  creado_en: "2026-12-14T10:00:00Z",
};
const ALERTA_1 = {
  id: "alerta-1",
  anio_escolar_id: "anio-1",
  regla_id: "regla-1",
  regla_nombre: "Notas bajas",
  tipo: "BRECHA_ACADEMICA",
  estudiante_id: "estu-1",
  run: "20500001-5",
  nombres: "Ana",
  apellidos: "Pérez",
  curso_id: "curso-1",
  curso: "5° Básico A",
  periodo: "Semestre 1",
  valor: 4.5,
  umbral: 4.5,
  operador: "MENOR_O_IGUAL",
  destinatario: "UTP",
  estado: "ABIERTA",
  mensaje: "Brecha académica: 4.5 en Semestre 1 (regla menor o igual que 4.5).",
  sugerencia: "Revisar la evolución por período.",
  creado_en: "2026-12-15T10:00:00Z",
  actualizado_en: "2026-12-15T10:00:00Z",
};
const ALERTA_2 = {
  ...ALERTA_1,
  id: "alerta-2",
  regla_id: "regla-2",
  regla_nombre: "DIA bajo",
  tipo: "BRECHA_DIA",
  estudiante_id: "estu-2",
  run: "20500002-3",
  nombres: "Bruno",
  apellidos: "Soto",
  periodo: "INICIAL",
  valor: 50,
  umbral: 60,
  operador: "MENOR_QUE",
  destinatario: "DIRECTOR",
  estado: "RESUELTA",
  mensaje: "Brecha en hito DIA: 50 en INICIAL (regla menor que 60).",
  sugerencia: "Revisar el hito con la UTP.",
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
        <PaginaAlertas />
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
  if (ruta.startsWith("/api/establecimientos/est-1/cursos?")) return json([CURSO]);
  return null;
}

describe("PaginaAlertas", () => {
  it("lista alertas, filtra por estado y actualiza el estado", async () => {
    let alertas = [ALERTA_1, ALERTA_2] as (typeof ALERTA_1)[];
    const espia = vi.fn(async (ruta: string, opciones?: RequestInit) => {
      const fija = base(ruta);
      if (fija) return fija;
      if (
        ruta === "/api/establecimientos/est-1/alertas/alerta-1" &&
        opciones?.method === "PATCH"
      ) {
        const cuerpo = JSON.parse(String(opciones.body));
        alertas = alertas.map((alerta) =>
          alerta.id === "alerta-1"
            ? { ...alerta, estado: cuerpo.estado }
            : alerta,
        );
        return json(alertas.find((alerta) => alerta.id === "alerta-1"));
      }
      if (ruta.startsWith("/api/establecimientos/est-1/alertas?")) {
        const parametros = new URL(ruta, "http://prueba").searchParams;
        const estado = parametros.get("estado");
        const tipo = parametros.get("tipo");
        return json(
          alertas.filter(
            (alerta) =>
              (!estado || alerta.estado === estado) &&
              (!tipo || alerta.tipo === tipo),
          ),
        );
      }
      return json({}, 404);
    });
    vi.stubGlobal("fetch", espia);
    renderizar();
    const usuario = userEvent.setup();

    const fila = (
      await screen.findByText(ALERTA_1.mensaje)
    ).closest("tr") as HTMLElement;
    expect(within(fila).getByText("Pérez, Ana")).toBeInTheDocument();
    expect(within(fila).getByText("Semestre 1")).toBeInTheDocument();
    expect(within(fila).getByText("4.50")).toBeInTheDocument();
    expect(within(fila).getByText("Brecha académica / asistencia")).toBeInTheDocument();
    expect(screen.getByText(ALERTA_2.mensaje)).toBeInTheDocument();

    const selector = within(fila).getByLabelText(
      /Estado de la alerta de Pérez, Ana/i,
    );
    await usuario.selectOptions(selector, "EN_REVISION");
    await waitFor(() =>
      expect(selector).toHaveValue("EN_REVISION"),
    );
    const llamada = espia.mock.calls.find(
      ([ruta, opciones]) =>
        ruta === "/api/establecimientos/est-1/alertas/alerta-1" &&
        opciones?.method === "PATCH",
    );
    expect(JSON.parse(String(llamada?.[1]?.body))).toEqual({
      estado: "EN_REVISION",
    });

    await usuario.selectOptions(
      screen.getByLabelText("Filtrar por estado"),
      "RESUELTA",
    );
    await waitFor(() =>
      expect(screen.queryByText(ALERTA_1.mensaje)).not.toBeInTheDocument(),
    );
    expect(screen.getByText(ALERTA_2.mensaje)).toBeInTheDocument();
    expect(
      espia.mock.calls.some(([ruta]) =>
        String(ruta).includes("anio_escolar_id=anio-1&estado=RESUELTA"),
      ),
    ).toBe(true);

    await usuario.selectOptions(screen.getByLabelText("Filtrar por tipo"), "BRECHA_DIA");
    await waitFor(() =>
      expect(
        espia.mock.calls.some(([ruta]) => String(ruta).includes("tipo=BRECHA_DIA")),
      ).toBe(true),
    );
    await usuario.selectOptions(screen.getByLabelText("Filtrar por destinatario"), "DIRECTOR");
    await waitFor(() =>
      expect(
        espia.mock.calls.some(([ruta]) =>
          String(ruta).includes("destinatario=DIRECTOR"),
        ),
      ).toBe(true),
    );
    await usuario.selectOptions(screen.getByLabelText("Curso"), "curso-1");
    await waitFor(() =>
      expect(
        espia.mock.calls.some(([ruta]) => String(ruta).includes("curso_id=curso-1")),
      ).toBe(true),
    );
  });

  it("genera alertas y muestra el resumen de la evaluación", async () => {
    let alertas: (typeof ALERTA_1)[] = [];
    const espia = vi.fn(async (ruta: string, opciones?: RequestInit) => {
      const fija = base(ruta);
      if (fija) return fija;
      if (
        ruta === "/api/establecimientos/est-1/alertas/generar" &&
        opciones?.method === "POST"
      ) {
        alertas = [ALERTA_1];
        return json({
          reglas_evaluadas: 4,
          alertas_creadas: 1,
          alertas_omitidas: 2,
        });
      }
      if (ruta.startsWith("/api/establecimientos/est-1/alertas?")) {
        return json(alertas);
      }
      return json({}, 404);
    });
    vi.stubGlobal("fetch", espia);
    renderizar();
    const usuario = userEvent.setup();

    expect(
      await screen.findByText(/No hay alertas para los filtros seleccionados/i),
    ).toBeInTheDocument();

    await usuario.click(screen.getByRole("button", { name: /generar alertas/i }));
    expect(
      await screen.findByText(
        /4 regla\(s\) evaluada\(s\): 1 alerta\(s\) nueva\(s\) y 2 omitida\(s\) por duplicado/i,
      ),
    ).toBeInTheDocument();
    expect(await screen.findByText(ALERTA_1.mensaje)).toBeInTheDocument();
    const llamada = espia.mock.calls.find(
      ([ruta, opciones]) =>
        ruta === "/api/establecimientos/est-1/alertas/generar" &&
        opciones?.method === "POST",
    );
    expect(JSON.parse(String(llamada?.[1]?.body))).toEqual({
      anio_escolar_id: "anio-1",
    });
  });

  it("muestra el año cerrado en solo lectura", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async (ruta: string) => {
        const fija = base(ruta, "CERRADO");
        if (fija) return fija;
        if (ruta.startsWith("/api/establecimientos/est-1/alertas?")) {
          return json([ALERTA_1]);
        }
        return json({}, 404);
      }),
    );
    renderizar();

    expect(
      await screen.findByText(/las alertas son de solo lectura/i),
    ).toBeInTheDocument();
    const fila = (
      await screen.findByText(ALERTA_1.mensaje)
    ).closest("tr") as HTMLElement;
    expect(screen.getByRole("button", { name: /generar alertas/i })).toBeDisabled();
    expect(within(fila).getByRole("combobox")).toBeDisabled();
  });
});
