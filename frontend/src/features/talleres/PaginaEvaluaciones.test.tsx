import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { ProveedorEstablecimiento } from "../nucleo/contextoEstablecimiento";
import { PaginaEvaluaciones } from "./PaginaEvaluaciones";

const ESTABLECIMIENTO = { id: "est-1", nombre: "Liceo", rut: null, activo: true, creado_en: "2026-12-14T10:00:00Z" };
const ANIO = { id: "anio-1", nombre: "2026", estado: "ACTIVO", fecha_inicio: null, fecha_fin: null, creado_en: "2026-12-14T10:00:00Z" };
const TALLER = {
  id: "taller-1",
  anio_escolar_id: "anio-1",
  accion_pme_id: "acc-1",
  codigo_estandar: "8.2",
  tipo: "TALLER",
  nombre: "Taller de teatro",
  descripcion: "",
  fecha_inicio: null,
  fecha_fin: null,
  lugar: "",
  responsable: "",
  sesion_publica_id: null,
  creado_en: "2026-12-14T11:00:00Z",
};
const INSTRUMENTO = {
  id: "inst-1",
  taller_id: "taller-1",
  anio_escolar_id: "anio-1",
  nombre: "Checklist de taller",
  tipo: "CHECKLIST",
  descripcion: "",
  versiones: [{ id: "v-1", numero: 1, estado: "VALIDADO", creado_en: "2026-12-14T12:00:00Z" }],
  creado_en: "2026-12-14T12:00:00Z",
};
const VERSION_DETALLE = {
  id: "v-1",
  instrumento_id: "inst-1",
  numero: 1,
  estado: "VALIDADO",
  creado_en: "2026-12-14T12:00:00Z",
  criterios: [
    { id: "c1", orden: 1, nombre: "Participa", descripcion: "", puntaje_maximo: 10, niveles: [] },
    { id: "c2", orden: 2, nombre: "Colabora", descripcion: "", puntaje_maximo: 5, niveles: [] },
  ],
};
const ESTUDIANTE = {
  id: "estu-1",
  anio_escolar_id: "anio-1",
  curso_id: "curso-1",
  run: "20100001-5",
  nombres: "Ana",
  apellidos: "Pérez",
  creado_en: "2026-12-14T11:30:00Z",
};
const EVALUACION = {
  id: "eval-1",
  taller_id: "taller-1",
  version_id: "v-1",
  fecha: "2026-05-10",
  creado_en: "2026-12-14T13:00:00Z",
};
const RESULTADO = {
  id: "res-1",
  estudiante_id: "estu-1",
  run: "20100001-5",
  nombres: "Ana",
  apellidos: "Pérez",
  puntaje_total: 13,
  puntaje_maximo: 15,
  porcentaje_logro: 86.67,
  creado_en: "2026-12-14T13:05:00Z",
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
        <PaginaEvaluaciones />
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

function base(ruta: string): Response | null {
  if (ruta === "/api/establecimientos") return json([ESTABLECIMIENTO]);
  if (ruta === "/api/establecimientos/est-1/anios") return json([ANIO]);
  if (ruta.startsWith("/api/establecimientos/est-1/talleres?")) return json([TALLER]);
  if (ruta.startsWith("/api/establecimientos/est-1/estudiantes?")) return json([ESTUDIANTE]);
  if (ruta === "/api/establecimientos/est-1/talleres/taller-1/instrumentos") {
    return json([INSTRUMENTO]);
  }
  if (ruta === "/api/establecimientos/est-1/instrumentos/inst-1/versiones/v-1") {
    return json(VERSION_DETALLE);
  }
  return null;
}

describe("PaginaEvaluaciones", () => {
  it("muestra los resultados con porcentaje de logro", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async (ruta: string) => {
        const fija = base(ruta);
        if (fija) return fija;
        if (ruta === "/api/establecimientos/est-1/talleres/taller-1/evaluaciones") {
          return json([EVALUACION]);
        }
        if (ruta === "/api/establecimientos/est-1/evaluaciones/eval-1") {
          return json({ ...EVALUACION, resultados: [RESULTADO] });
        }
        return json({}, 404);
      }),
    );
    renderizar();

    expect(await screen.findByText("Pérez, Ana")).toBeInTheDocument();
    expect(screen.getByText("13/15")).toBeInTheDocument();
    expect(screen.getByText("86.67%")).toBeInTheDocument();
  });

  it("crea la evaluación y evalúa a un estudiante", async () => {
    const evaluaciones: unknown[] = [];
    let evaluado = false;
    const espia = vi.fn(async (ruta: string, opciones?: RequestInit) => {
      const fija = base(ruta);
      if (fija) return fija;
      if (
        ruta === "/api/establecimientos/est-1/talleres/taller-1/evaluaciones" &&
        opciones?.method === "POST"
      ) {
        evaluaciones.push(EVALUACION);
        return json(EVALUACION, 201);
      }
      if (ruta === "/api/establecimientos/est-1/talleres/taller-1/evaluaciones") {
        return json(evaluaciones);
      }
      if (
        ruta === "/api/establecimientos/est-1/evaluaciones/eval-1/estudiantes" &&
        opciones?.method === "POST"
      ) {
        evaluado = true;
        return json(RESULTADO, 201);
      }
      if (ruta === "/api/establecimientos/est-1/evaluaciones/eval-1") {
        return json({ ...EVALUACION, resultados: evaluado ? [RESULTADO] : [] });
      }
      return json({}, 404);
    });
    vi.stubGlobal("fetch", espia);
    renderizar();
    const usuario = userEvent.setup();

    await usuario.click(
      await screen.findByRole("button", { name: /crear evaluación/i }),
    );
    const participa = await screen.findByLabelText("Puntaje de Participa");
    await usuario.clear(participa);
    await usuario.type(participa, "8");
    const colabora = screen.getByLabelText("Puntaje de Colabora");
    await usuario.clear(colabora);
    await usuario.type(colabora, "5");
    await usuario.click(screen.getByRole("button", { name: /^evaluar$/i }));

    const llamada = espia.mock.calls.find(
      ([ruta, opciones]) =>
        ruta === "/api/establecimientos/est-1/evaluaciones/eval-1/estudiantes" &&
        opciones?.method === "POST",
    );
    expect(JSON.parse(String(llamada?.[1]?.body))).toEqual({
      estudiante_id: "estu-1",
      resultados: [
        { criterio_id: "c1", puntaje: 8 },
        { criterio_id: "c2", puntaje: 5 },
      ],
    });
    expect(await screen.findByText("86.67%")).toBeInTheDocument();
  });
});
