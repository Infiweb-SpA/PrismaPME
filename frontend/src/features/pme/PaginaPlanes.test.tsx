import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { ProveedorEstablecimiento } from "../nucleo/contextoEstablecimiento";
import { PaginaPlanes } from "./PaginaPlanes";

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

const PLAN = {
  id: "plan-1",
  anio_escolar_id: "anio-1",
  nombre: "Plan de convivencia",
  descripcion: "",
  creado_en: "2026-12-14T12:00:00Z",
};

const REUNION = {
  id: "reunion-1",
  plan_local_id: "plan-1",
  anio_escolar_id: "anio-1",
  titulo: "Reunión mensual",
  fecha: "2026-04-10",
  descripcion: "",
  sesion_publica_id: null,
  creado_en: "2026-12-14T12:10:00Z",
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
        <PaginaPlanes />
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

describe("PaginaPlanes", () => {
  it("crea un plan local y una reunión", async () => {
    const planes: unknown[] = [];
    const reuniones: unknown[] = [];
    const espia = vi.fn(async (ruta: string, opciones?: RequestInit) => {
      if (ruta === "/api/establecimientos") return json([ESTABLECIMIENTO]);
      if (ruta === "/api/establecimientos/est-1/anios") return json([ANIO]);
      if (ruta === "/api/establecimientos/est-1/planes-locales") {
        if (opciones?.method === "POST") {
          planes.push({ ...PLAN, id: "plan-2", nombre: "Plan nuevo" });
          return json(planes[planes.length - 1], 201);
        }
        return json(planes);
      }
      if (ruta.startsWith("/api/establecimientos/est-1/planes-locales?")) {
        return json(planes);
      }
      if (ruta === "/api/establecimientos/est-1/planes-locales/plan-2/reuniones") {
        if (opciones?.method === "POST") {
          reuniones.push({ ...REUNION, id: "reunion-2", titulo: "Primera reunión" });
          return json(reuniones[reuniones.length - 1], 201);
        }
        return json(reuniones);
      }
      if (ruta.endsWith("/acuerdos")) return json([]);
      return json({}, 404);
    });
    vi.stubGlobal("fetch", espia);
    renderizar();
    const usuario = userEvent.setup();

    await screen.findByText(/todavía no hay planes/i);
    await usuario.type(screen.getByLabelText(/nuevo plan local/i), "Plan nuevo");
    await usuario.click(screen.getByRole("button", { name: /crear plan/i }));

    expect(await screen.findByRole("button", { name: "Plan nuevo" })).toBeInTheDocument();
    await usuario.type(screen.getByLabelText("Título"), "Primera reunión");
    await usuario.type(screen.getByLabelText("Fecha"), "2026-04-17");
    await usuario.click(screen.getByRole("button", { name: /crear reunión/i }));

    expect(await screen.findByRole("button", { name: "Primera reunión" })).toBeInTheDocument();
    const llamadaPlan = espia.mock.calls.find(
      ([ruta, opciones]) =>
        ruta === "/api/establecimientos/est-1/planes-locales" &&
        opciones?.method === "POST",
    );
    expect(JSON.parse(String(llamadaPlan?.[1]?.body))).toEqual({
      anio_escolar_id: "anio-1",
      nombre: "Plan nuevo",
      descripcion: "",
    });
  });

  it("genera enlace de asistencia y registra un acuerdo", async () => {
    const acuerdos: unknown[] = [];
    const espia = vi.fn(async (ruta: string, opciones?: RequestInit) => {
      if (ruta === "/api/establecimientos") return json([ESTABLECIMIENTO]);
      if (ruta === "/api/establecimientos/est-1/anios") return json([ANIO]);
      if (ruta.startsWith("/api/establecimientos/est-1/planes-locales?")) {
        return json([PLAN]);
      }
      if (ruta === "/api/establecimientos/est-1/planes-locales/plan-1/reuniones") {
        return json([REUNION]);
      }
      if (ruta === "/api/establecimientos/est-1/reuniones/reunion-1/acceso") {
        return json(
          {
            sesion_publica_id: "ses-1",
            token: "tok-asistencia",
            expira_en: "2026-12-14T15:00:00Z",
          },
          201,
        );
      }
      if (ruta === "/api/establecimientos/est-1/reuniones/reunion-1/acuerdos") {
        if (opciones?.method === "POST") {
          const acuerdo = {
            id: "acu-1",
            reunion_id: "reunion-1",
            texto: "Jornada en mayo",
            responsable: null,
            fecha_compromiso: null,
            creado_en: "2026-12-14T12:20:00Z",
          };
          acuerdos.push(acuerdo);
          return json(acuerdo, 201);
        }
        return json(acuerdos);
      }
      if (ruta.endsWith("/registros")) return json([]);
      return json({}, 404);
    });
    vi.stubGlobal("fetch", espia);
    renderizar();
    const usuario = userEvent.setup();

    await screen.findByRole("button", { name: "Reunión mensual" });
    await usuario.click(screen.getByRole("button", { name: "Reunión mensual" }));
    await usuario.click(
      await screen.findByRole("button", { name: /generar enlace de asistencia/i }),
    );

    expect(await screen.findByText(/\/p\/tok-asistencia/)).toBeInTheDocument();

    await usuario.type(screen.getByLabelText("Acuerdo"), "Jornada en mayo");
    await usuario.click(screen.getByRole("button", { name: /registrar acuerdo/i }));

    expect(await screen.findByText("Jornada en mayo")).toBeInTheDocument();
    const llamada = espia.mock.calls.find(
      ([ruta, opciones]) =>
        ruta === "/api/establecimientos/est-1/reuniones/reunion-1/acuerdos" &&
        opciones?.method === "POST",
    );
    expect(JSON.parse(String(llamada?.[1]?.body))).toEqual({
      texto: "Jornada en mayo",
    });
  });
});
