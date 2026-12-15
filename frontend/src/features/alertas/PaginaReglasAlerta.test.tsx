import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { ProveedorEstablecimiento } from "../nucleo/contextoEstablecimiento";
import { PaginaReglasAlerta } from "./PaginaReglasAlerta";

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
const REGLA_1 = {
  id: "regla-1",
  anio_escolar_id: "anio-1",
  nombre: "Notas bajas",
  descripcion: "Avisar al equipo",
  tipo: "BRECHA_ACADEMICA",
  operador: "MENOR_O_IGUAL",
  umbral: 50,
  destinatario: "DIRECTOR",
  activa: true,
  creado_en: "2026-12-15T10:00:00Z",
  actualizado_en: "2026-12-15T10:00:00Z",
};
const REGLA_2 = {
  ...REGLA_1,
  id: "regla-2",
  nombre: "DIA crítico",
  descripcion: "",
  tipo: "BRECHA_DIA",
  operador: "MENOR_QUE",
  umbral: 40,
  destinatario: "UTP",
  activa: false,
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
        <PaginaReglasAlerta />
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
  return null;
}

describe("PaginaReglasAlerta", () => {
  it("lista reglas, muestra condición y filtra por tipo", async () => {
    const espia = vi.fn(async (ruta: string) => {
      const fija = base(ruta);
      if (fija) return fija;
      if (ruta.startsWith("/api/establecimientos/est-1/reglas-alerta")) {
        if (ruta.includes("tipo=BRECHA_DIA")) return json([REGLA_2]);
        if (ruta.includes("tipo=CONVIVENCIA")) return json([]);
        return json([REGLA_1, REGLA_2]);
      }
      return json({}, 404);
    });
    vi.stubGlobal("fetch", espia);
    renderizar();
    const usuario = userEvent.setup();

    expect(await screen.findByText("Notas bajas")).toBeInTheDocument();
    expect(screen.getByText("DIA crítico")).toBeInTheDocument();
    expect(screen.getByText("Menor o igual que 50")).toBeInTheDocument();
    expect(screen.getAllByText("Dirección").length).toBeGreaterThan(0);
    expect(screen.getByText("Activa")).toBeInTheDocument();
    expect(screen.getByText("Inactiva")).toBeInTheDocument();

    await usuario.selectOptions(screen.getByLabelText("Filtrar por tipo"), "BRECHA_DIA");
    await waitFor(() => expect(screen.queryByText("Notas bajas")).not.toBeInTheDocument());
    expect(screen.getByText("DIA crítico")).toBeInTheDocument();
    expect(
      espia.mock.calls.some(([ruta]) =>
        String(ruta).includes("anio_escolar_id=anio-1&tipo=BRECHA_DIA"),
      ),
    ).toBe(true);

    await usuario.selectOptions(screen.getByLabelText("Filtrar por tipo"), "CONVIVENCIA");
    expect(
      await screen.findByText(/No hay reglas de alerta configuradas/i),
    ).toBeInTheDocument();
  });

  it("crea, edita, activa, desactiva y elimina una regla", async () => {
    let reglas = [REGLA_1] as (typeof REGLA_1)[];
    const espia = vi.fn(async (ruta: string, opciones?: RequestInit) => {
      const fija = base(ruta);
      if (fija) return fija;
      if (
        ruta === "/api/establecimientos/est-1/reglas-alerta" &&
        opciones?.method === "POST"
      ) {
        const cuerpo = JSON.parse(String(opciones.body));
        const nueva = {
          ...REGLA_1,
          id: "regla-nueva",
          ...cuerpo,
          creado_en: "2026-12-15T11:00:00Z",
          actualizado_en: "2026-12-15T11:00:00Z",
        };
        reglas = [...reglas, nueva];
        return json(nueva, 201);
      }
      if (
        ruta === "/api/establecimientos/est-1/reglas-alerta/regla-nueva" &&
        opciones?.method === "PATCH"
      ) {
        const cuerpo = JSON.parse(String(opciones.body));
        reglas = reglas.map((regla) =>
          regla.id === "regla-nueva" ? { ...regla, ...cuerpo } : regla,
        );
        return json(reglas.find((regla) => regla.id === "regla-nueva"));
      }
      if (
        ruta === "/api/establecimientos/est-1/reglas-alerta/regla-nueva" &&
        opciones?.method === "DELETE"
      ) {
        reglas = reglas.filter((regla) => regla.id !== "regla-nueva");
        return new Response(null, { status: 204 });
      }
      if (ruta.startsWith("/api/establecimientos/est-1/reglas-alerta")) {
        return json(reglas);
      }
      return json({}, 404);
    });
    vi.stubGlobal("fetch", espia);
    renderizar();
    const usuario = userEvent.setup();

    await usuario.type(await screen.findByLabelText("Nombre"), "Regla nueva");
    const umbral = screen.getByLabelText("Umbral (0-100)");
    await usuario.clear(umbral);
    await usuario.type(umbral, "150");
    await usuario.click(screen.getByRole("button", { name: /crear regla/i }));
    expect(
      await screen.findByText(/El umbral debe ser un número entre 0 y 100/i),
    ).toBeInTheDocument();
    expect(
      espia.mock.calls.some(
        ([ruta, opciones]) =>
          ruta === "/api/establecimientos/est-1/reglas-alerta" &&
          opciones?.method === "POST",
      ),
    ).toBe(false);

    await usuario.clear(umbral);
    await usuario.type(umbral, "60");
    await usuario.selectOptions(screen.getByLabelText("Tipo"), "HABILIDAD");
    await usuario.selectOptions(screen.getByLabelText("Operador"), "MAYOR_QUE");
    await usuario.selectOptions(screen.getByLabelText("Destinatario"), "DOCENTE");
    await usuario.type(screen.getByLabelText("Descripción"), "Seguimiento");
    await usuario.click(screen.getByRole("button", { name: /crear regla/i }));

    const fila = (await screen.findByText("Regla nueva")).closest("tr");
    expect(fila).not.toBeNull();
    const llamadaCrear = espia.mock.calls.find(
      ([ruta, opciones]) =>
        ruta === "/api/establecimientos/est-1/reglas-alerta" &&
        opciones?.method === "POST",
    );
    expect(JSON.parse(String(llamadaCrear?.[1]?.body))).toMatchObject({
      anio_escolar_id: "anio-1",
      nombre: "Regla nueva",
      descripcion: "Seguimiento",
      tipo: "HABILIDAD",
      operador: "MAYOR_QUE",
      umbral: 60,
      destinatario: "DOCENTE",
      activa: true,
    });

    await usuario.click(
      within(fila as HTMLElement).getByRole("button", { name: /editar/i }),
    );
    expect(
      screen.getByRole("heading", { name: /editar regla de alerta/i }),
    ).toBeInTheDocument();
    const umbralEdicion = screen.getByLabelText("Umbral (0-100)");
    await usuario.clear(umbralEdicion);
    await usuario.type(umbralEdicion, "65");
    await usuario.click(screen.getByRole("button", { name: /guardar cambios/i }));

    const filaEditada = (await screen.findByText("Mayor que 65")).closest("tr");
    expect(filaEditada).not.toBeNull();
    await usuario.click(
      within(filaEditada as HTMLElement).getByRole("button", { name: /desactivar/i }),
    );
    await waitFor(() =>
      expect(
        within(
          (screen.getByText("Regla nueva").closest("tr") as HTMLElement) ?? document.body,
        ).getByText("Inactiva"),
      ).toBeInTheDocument(),
    );

    await usuario.click(
      within(
        screen.getByText("Regla nueva").closest("tr") as HTMLElement,
      ).getByRole("button", { name: /activar/i }),
    );
    await waitFor(() =>
      expect(
        within(
          screen.getByText("Regla nueva").closest("tr") as HTMLElement,
        ).getByText("Activa"),
      ).toBeInTheDocument(),
    );

    await usuario.click(
      within(
        screen.getByText("Regla nueva").closest("tr") as HTMLElement,
      ).getByRole("button", { name: /eliminar/i }),
    );
    await waitFor(() =>
      expect(screen.queryByText("Regla nueva")).not.toBeInTheDocument(),
    );
    expect(
      espia.mock.calls.some(
        ([ruta, opciones]) =>
          ruta === "/api/establecimientos/est-1/reglas-alerta/regla-nueva" &&
          opciones?.method === "DELETE",
      ),
    ).toBe(true);
  });

  it("muestra el año cerrado en solo lectura", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async (ruta: string) => {
        const fija = base(ruta, "CERRADO");
        if (fija) return fija;
        if (ruta.startsWith("/api/establecimientos/est-1/reglas-alerta")) {
          return json([REGLA_1]);
        }
        return json({}, 404);
      }),
    );
    renderizar();

    expect(
      await screen.findByText(/las reglas de alerta son de solo lectura/i),
    ).toBeInTheDocument();
    await screen.findByText("Notas bajas");
    expect(screen.getByRole("button", { name: /crear regla/i })).toBeDisabled();
    expect(screen.getByRole("button", { name: /editar/i })).toBeDisabled();
    expect(screen.getByRole("button", { name: /desactivar/i })).toBeDisabled();
    expect(screen.getByRole("button", { name: /eliminar/i })).toBeDisabled();
  });
});
