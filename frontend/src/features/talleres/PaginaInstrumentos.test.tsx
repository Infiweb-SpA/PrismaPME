import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { ProveedorEstablecimiento } from "../nucleo/contextoEstablecimiento";
import { PaginaInstrumentos } from "./PaginaInstrumentos";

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
  creado_en: "2026-12-14T11:00:00Z",
};

const INSTRUMENTO = {
  id: "inst-1",
  taller_id: "taller-1",
  anio_escolar_id: "anio-1",
  nombre: "Pauta de observación",
  tipo: "CHECKLIST",
  descripcion: "",
  versiones: [
    {
      id: "v-1",
      numero: 1,
      estado: "BORRADOR",
      creado_en: "2026-12-14T12:00:00Z",
    },
  ],
  creado_en: "2026-12-14T12:00:00Z",
};

const DETALLE = {
  id: "v-1",
  instrumento_id: "inst-1",
  numero: 1,
  estado: "BORRADOR",
  creado_en: "2026-12-14T12:00:00Z",
  criterios: [
    {
      id: "crit-1",
      orden: 1,
      nombre: "Participa",
      descripcion: "",
      puntaje_maximo: 10,
      niveles: [],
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
        <PaginaInstrumentos />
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
  if (ruta.startsWith("/api/establecimientos/est-1/talleres?")) {
    return json([TALLER]);
  }
  return null;
}

describe("PaginaInstrumentos", () => {
  it("edita la definición de una versión en borrador", async () => {
    const espia = vi.fn(async (ruta: string, opciones?: RequestInit) => {
      const fija = base(ruta);
      if (fija) return fija;
      if (ruta === "/api/establecimientos/est-1/talleres/taller-1/instrumentos") {
        return json([INSTRUMENTO]);
      }
      if (ruta === "/api/establecimientos/est-1/instrumentos/inst-1/versiones/v-1") {
        if (opciones?.method === "PUT") return json(DETALLE);
        return json(DETALLE);
      }
      return json({}, 404);
    });
    vi.stubGlobal("fetch", espia);
    renderizar();
    const usuario = userEvent.setup();

    const campo = await screen.findByLabelText("Nombre criterio 1");
    expect(campo).toHaveValue("Participa");
    await usuario.clear(campo);
    await usuario.type(campo, "Participa activamente");
    await usuario.click(screen.getByRole("button", { name: /guardar definición/i }));

    const llamada = espia.mock.calls.find(
      ([ruta, opciones]) =>
        ruta === "/api/establecimientos/est-1/instrumentos/inst-1/versiones/v-1" &&
        opciones?.method === "PUT",
    );
    expect(JSON.parse(String(llamada?.[1]?.body))).toEqual({
      criterios: [
        {
          nombre: "Participa activamente",
          descripcion: "",
          puntaje_maximo: 10,
          niveles: [],
        },
      ],
    });
  });

  it("crea un instrumento y una nueva versión", async () => {
    const versiones = [INSTRUMENTO.versiones[0]];
    let creado = false;
    const espia = vi.fn(async (ruta: string, opciones?: RequestInit) => {
      const fija = base(ruta);
      if (fija) return fija;
      if (
        ruta === "/api/establecimientos/est-1/talleres/taller-1/instrumentos" &&
        opciones?.method === "POST"
      ) {
        creado = true;
        return json(
          {
            ...INSTRUMENTO,
            id: "inst-2",
            nombre: "Rúbrica de exposición",
            tipo: "RUBRICA",
            versiones,
          },
          201,
        );
      }
      if (ruta === "/api/establecimientos/est-1/talleres/taller-1/instrumentos") {
        return json(
          creado
            ? [
                {
                  ...INSTRUMENTO,
                  id: "inst-2",
                  nombre: "Rúbrica de exposición",
                  tipo: "RUBRICA",
                  versiones,
                },
              ]
            : [],
        );
      }
      if (
        ruta === "/api/establecimientos/est-1/instrumentos/inst-2/versiones" &&
        opciones?.method === "POST"
      ) {
        return json({ ...DETALLE, id: "v-2", instrumento_id: "inst-2", numero: 2 }, 201);
      }
      if (ruta.includes("/instrumentos/inst-2/versiones/")) {
        return json({ ...DETALLE, id: "v-2", instrumento_id: "inst-2", numero: 2 });
      }
      return json({}, 404);
    });
    vi.stubGlobal("fetch", espia);
    renderizar();
    const usuario = userEvent.setup();

    await screen.findByText(/sin instrumentos/i);
    await usuario.type(screen.getByLabelText("Nombre"), "Rúbrica de exposición");
    await usuario.selectOptions(screen.getByLabelText("Tipo"), "RUBRICA");
    await usuario.click(screen.getByRole("button", { name: /crear instrumento/i }));

    expect(
      await screen.findByRole("button", { name: "Rúbrica de exposición" }),
    ).toBeInTheDocument();
    const creacion = espia.mock.calls.find(
      ([ruta, opciones]) =>
        ruta === "/api/establecimientos/est-1/talleres/taller-1/instrumentos" &&
        opciones?.method === "POST",
    );
    expect(JSON.parse(String(creacion?.[1]?.body))).toEqual({
      nombre: "Rúbrica de exposición",
      tipo: "RUBRICA",
      descripcion: "",
    });

    await usuario.click(screen.getByRole("button", { name: /nueva versión/i }));
    const nuevaVersion = espia.mock.calls.find(
      ([ruta, opciones]) =>
        ruta === "/api/establecimientos/est-1/instrumentos/inst-2/versiones" &&
        opciones?.method === "POST",
    );
    expect(nuevaVersion).toBeDefined();
  });

  it("observa una versión en revisión con observaciones", async () => {
    const enRevision = {
      ...INSTRUMENTO,
      versiones: [{ ...INSTRUMENTO.versiones[0], estado: "EN_REVISION" }],
    };
    let revisada = false;
    const espia = vi.fn(async (ruta: string, opciones?: RequestInit) => {
      const fija = base(ruta);
      if (fija) return fija;
      if (ruta === "/api/establecimientos/est-1/talleres/taller-1/instrumentos") {
        return json([enRevision]);
      }
      if (
        ruta ===
          "/api/establecimientos/est-1/instrumentos/inst-1/versiones/v-1/revisar" &&
        opciones?.method === "POST"
      ) {
        revisada = true;
        return json({
          ...DETALLE,
          estado: "OBSERVADO",
          observaciones: "Falta nivel inicial",
          revisada_por_nombre: "Utp",
        });
      }
      if (ruta === "/api/establecimientos/est-1/instrumentos/inst-1/versiones/v-1") {
        return json({
          ...DETALLE,
          estado: revisada ? "OBSERVADO" : "EN_REVISION",
          observaciones: revisada ? "Falta nivel inicial" : null,
          revisada_por_nombre: revisada ? "Utp" : null,
        });
      }
      return json({}, 404);
    });
    vi.stubGlobal("fetch", espia);
    renderizar();
    const usuario = userEvent.setup();

    const observaciones = await screen.findByLabelText(
      /observaciones de revisión/i,
    );
    await usuario.type(observaciones, "Falta nivel inicial");
    await usuario.click(screen.getByRole("button", { name: /^observar$/i }));

    const llamada = espia.mock.calls.find(
      ([ruta, opciones]) =>
        ruta ===
          "/api/establecimientos/est-1/instrumentos/inst-1/versiones/v-1/revisar" &&
        opciones?.method === "POST",
    );
    expect(JSON.parse(String(llamada?.[1]?.body))).toEqual({
      resultado: "OBSERVADO",
      observaciones: "Falta nivel inicial",
    });
    expect(
      await screen.findByText(/Observaciones: Falta nivel inicial/i),
    ).toBeInTheDocument();
  });
});
