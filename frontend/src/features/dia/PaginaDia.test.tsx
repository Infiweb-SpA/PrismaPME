import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { ProveedorEstablecimiento } from "../nucleo/contextoEstablecimiento";
import { PaginaDia } from "./PaginaDia";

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
const ESTUDIANTE = {
  id: "estu-1",
  anio_escolar_id: "anio-1",
  curso_id: "curso-1",
  run: "20300001-5",
  nombres: "Ana",
  apellidos: "Pérez",
  creado_en: "2026-12-14T11:00:00Z",
};
const RESULTADO = {
  id: "res-1",
  anio_escolar_id: "anio-1",
  hito: "INICIAL",
  estudiante_id: "estu-1",
  run: "20300001-5",
  nombres: "Ana",
  apellidos: "Pérez",
  curso_id: "curso-1",
  curso: "5° Básico A",
  puntaje_global: 72.5,
  indicadores: [
    { id: "ind-1", nombre: "Lectura", puntaje: 80 },
    { id: "ind-2", nombre: "Matemática", puntaje: 65 },
  ],
  creado_en: "2026-12-15T10:00:00Z",
  actualizado_en: "2026-12-15T10:00:00Z",
};
const RESUMEN = [
  {
    curso_id: "curso-1",
    curso: "5° Básico A",
    total_estudiantes: 2,
    con_resultado: 1,
    promedio_global: 72.5,
  },
];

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
        <PaginaDia />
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

function base(ruta: string, anioEstado = "ACTIVO"): Response | null {
  if (ruta === "/api/establecimientos") return json([ESTABLECIMIENTO]);
  if (ruta === "/api/establecimientos/est-1/anios") {
    return json([{ ...ANIO, estado: anioEstado }]);
  }
  if (ruta.startsWith("/api/establecimientos/est-1/cursos?")) {
    return json([CURSO]);
  }
  if (ruta.startsWith("/api/establecimientos/est-1/estudiantes?")) {
    return json([ESTUDIANTE]);
  }
  return null;
}

describe("PaginaDia", () => {
  it("muestra los resultados DIA y el resumen por curso", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async (ruta: string) => {
        const fija = base(ruta);
        if (fija) return fija;
        if (ruta.startsWith("/api/establecimientos/est-1/resultados-dia/resumen")) {
          return json(RESUMEN);
        }
        if (ruta.startsWith("/api/establecimientos/est-1/resultados-dia?")) {
          return json([RESULTADO]);
        }
        return json({}, 404);
      }),
    );
    renderizar();

    expect(await screen.findByText("Pérez, Ana")).toBeInTheDocument();
    expect(screen.getByText("72.5")).toBeInTheDocument();
    expect(screen.getByText(/Lectura: 80 · Matemática: 65/)).toBeInTheDocument();
    expect(screen.getByText("1/2")).toBeInTheDocument();
    expect(screen.getByText("72.50")).toBeInTheDocument();
  });

  it("registra, edita y elimina un resultado DIA", async () => {
    let resultados = [RESULTADO] as typeof RESULTADO[];
    const espia = vi.fn(async (ruta: string, opciones?: RequestInit) => {
      const fija = base(ruta);
      if (fija) return fija;
      if (ruta.startsWith("/api/establecimientos/est-1/resultados-dia/resumen")) {
        return json(RESUMEN);
      }
      if (
        ruta === "/api/establecimientos/est-1/resultados-dia" &&
        opciones?.method === "POST"
      ) {
        const cuerpo = JSON.parse(String(opciones.body));
        const creado = {
          ...RESULTADO,
          id: "res-nuevo",
          hito: cuerpo.hito,
          puntaje_global: cuerpo.puntaje_global,
          indicadores: cuerpo.indicadores.map(
            (item: { nombre: string; puntaje: number }, indice: number) => ({
              id: `ind-n${indice}`,
              ...item,
            }),
          ),
        };
        resultados = [...resultados, creado];
        return json(creado, 201);
      }
      if (
        ruta === "/api/establecimientos/est-1/resultados-dia/res-nuevo" &&
        opciones?.method === "PATCH"
      ) {
        const cuerpo = JSON.parse(String(opciones.body));
        resultados = resultados.map((item) =>
          item.id === "res-nuevo"
            ? {
                ...item,
                puntaje_global: cuerpo.puntaje_global,
                indicadores: cuerpo.indicadores.map(
                  (indicador: { nombre: string; puntaje: number }, indice: number) => ({
                    id: `ind-e${indice}`,
                    ...indicador,
                  }),
                ),
              }
            : item,
        );
        return json(resultados.find((item) => item.id === "res-nuevo"));
      }
      if (
        ruta === "/api/establecimientos/est-1/resultados-dia/res-nuevo" &&
        opciones?.method === "DELETE"
      ) {
        resultados = resultados.filter((item) => item.id !== "res-nuevo");
        return new Response(null, { status: 204 });
      }
      if (ruta.startsWith("/api/establecimientos/est-1/resultados-dia?")) {
        return json(resultados);
      }
      return json({}, 404);
    });
    vi.stubGlobal("fetch", espia);
    renderizar();
    const usuario = userEvent.setup();

    const estudianteSelect = await screen.findByLabelText("Estudiante");
    await waitFor(() =>
      expect(
        within(estudianteSelect).getByRole("option", { name: /Pérez, Ana/ }),
      ).toBeInTheDocument(),
    );
    await usuario.type(
      screen.getByLabelText(/puntaje global/i),
      "88,25",
    );
    const indicadores = screen.getByLabelText(/indicadores/i);
    await usuario.type(indicadores, "Lectura 90");
    await usuario.click(
      screen.getByRole("button", { name: /registrar resultado/i }),
    );
    expect(
      await screen.findByText(/Línea de indicador inválida/i),
    ).toBeInTheDocument();
    await usuario.clear(indicadores);
    await usuario.type(indicadores, "Lectura: 90\nMatemática: 86,5");
    await usuario.click(
      screen.getByRole("button", { name: /registrar resultado/i }),
    );

    await screen.findByText("88.25");
    const llamadaCrear = espia.mock.calls.find(
      ([ruta, opciones]) =>
        ruta === "/api/establecimientos/est-1/resultados-dia" &&
        opciones?.method === "POST",
    );
    const cuerpoCrear = JSON.parse(String(llamadaCrear?.[1]?.body));
    expect(cuerpoCrear).toMatchObject({
      anio_escolar_id: "anio-1",
      estudiante_id: "estu-1",
      hito: "INICIAL",
      puntaje_global: 88.25,
    });
    expect(cuerpoCrear.indicadores).toEqual([
      { nombre: "Lectura", puntaje: 90 },
      { nombre: "Matemática", puntaje: 86.5 },
    ]);

    const fila = (await screen.findByText("88.25")).closest("tr");
    expect(fila).not.toBeNull();
    await usuario.click(within(fila as HTMLElement).getByRole("button", { name: /editar/i }));
    expect(screen.getByRole("heading", { name: /editar resultado dia/i })).toBeInTheDocument();
    const global = screen.getByLabelText(/puntaje global/i);
    await usuario.clear(global);
    await usuario.type(global, "91");
    await usuario.click(screen.getByRole("button", { name: /guardar cambios/i }));
    await screen.findByText("91");

    const filaEditada = (await screen.findByText("91")).closest("tr");
    expect(filaEditada).not.toBeNull();
    await usuario.click(
      within(filaEditada as HTMLElement).getByRole("button", { name: /eliminar/i }),
    );
    await waitFor(() =>
      expect(screen.queryByText("91")).not.toBeInTheDocument(),
    );
    expect(
      espia.mock.calls.some(
        ([ruta, opciones]) =>
          ruta === "/api/establecimientos/est-1/resultados-dia/res-nuevo" &&
          opciones?.method === "DELETE",
      ),
    ).toBe(true);
  });

  it("respeta el año cerrado en solo lectura", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async (ruta: string) => {
        const fija = base(ruta, "CERRADO");
        if (fija) return fija;
        if (ruta.startsWith("/api/establecimientos/est-1/resultados-dia/resumen")) {
          return json(RESUMEN);
        }
        if (ruta.startsWith("/api/establecimientos/est-1/resultados-dia?")) {
          return json([RESULTADO]);
        }
        return json({}, 404);
      }),
    );
    renderizar();

    expect(
      await screen.findByText(/los resultados DIA son de solo lectura/i),
    ).toBeInTheDocument();
    expect(
      await screen.findByRole("button", { name: /registrar resultado/i }),
    ).toBeDisabled();
    expect(screen.getByRole("button", { name: /editar/i })).toBeDisabled();
    expect(screen.getByRole("button", { name: /eliminar/i })).toBeDisabled();
  });
});
