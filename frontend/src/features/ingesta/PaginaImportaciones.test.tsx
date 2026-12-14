import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { ProveedorEstablecimiento } from "../nucleo/contextoEstablecimiento";
import { PaginaImportaciones } from "./PaginaImportaciones";

const ESTABLECIMIENTO = { id: "est-1", nombre: "Liceo", rut: null, activo: true, creado_en: "2026-12-14T10:00:00Z" };
const ANIO = { id: "anio-1", nombre: "2026", estado: "ACTIVO", fecha_inicio: null, fecha_fin: null, creado_en: "2026-12-14T10:00:00Z" };

const FILA_VALIDA = {
  numero: 2,
  run: "20200001-5",
  estudiante_id: "estu-1",
  estudiante: "Pérez, Ana",
  periodo: "General",
  asignatura: "Matemática",
  nota: 6.5,
  asistencia: null,
  anotacion: null,
  valida: true,
  errores: [],
};

const FILA_INVALIDA = {
  ...FILA_VALIDA,
  numero: 3,
  run: "12.345.678-9",
  estudiante_id: null,
  estudiante: null,
  valida: false,
  errores: ["El RUN no es válido."],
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
        <PaginaImportaciones />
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

function archivoCsv() {
  return new File(["RUN;Ramo;Nota\n20200001-5;Matemática;6,5\n"], "notas.csv", {
    type: "text/csv",
  });
}

function rutasBase(ruta: string): Response | null {
  if (ruta === "/api/establecimientos") return json([ESTABLECIMIENTO]);
  if (ruta === "/api/establecimientos/est-1/anios") return json([ANIO]);
  if (ruta === "/api/establecimientos/est-1/plantillas-importacion") return json([]);
  if (ruta.startsWith("/api/establecimientos/est-1/ingestas?")) return json([]);
  if (ruta === "/api/establecimientos/est-1/importaciones/columnas") {
    return json({ columnas: ["RUN", "Ramo", "Nota"] });
  }
  return null;
}

describe("PaginaImportaciones", () => {
  it("previsualiza y confirma una importación válida", async () => {
    const espia = vi.fn(async (ruta: string, opciones?: RequestInit) => {
      const fija = rutasBase(ruta);
      if (fija) return fija;
      if (ruta === "/api/establecimientos/est-1/importaciones/previsualizar") {
        return json({
          columnas: ["RUN", "Ramo", "Nota"],
          total_filas: 1,
          validas: 1,
          invalidas: 0,
          filas: [FILA_VALIDA],
        });
      }
      if (
        ruta === "/api/establecimientos/est-1/importaciones" &&
        opciones?.method === "POST"
      ) {
        return json(
          {
            id: "ing-1",
            anio_escolar_id: "anio-1",
            plantilla_id: null,
            nombre_archivo: "notas.csv",
            total_filas: 1,
            registros_creados: 1,
            creado_en: "2026-12-14T19:00:00Z",
          },
          201,
        );
      }
      return json({}, 404);
    });
    vi.stubGlobal("fetch", espia);
    renderizar();
    const usuario = userEvent.setup();

    await usuario.upload(
      await screen.findByLabelText(/archivo csv o xlsx/i),
      archivoCsv(),
    );
    await screen.findByText(/columnas detectadas: RUN, Ramo, Nota/i);
    await usuario.selectOptions(screen.getByLabelText("Asignatura"), "Ramo");
    await usuario.selectOptions(screen.getByLabelText("Nota"), "Nota");
    await usuario.click(screen.getByRole("button", { name: /previsualizar/i }));

    expect(
      await screen.findByText(/1 fila\(s\): 1 válida\(s\) y 0 inválida\(s\)/i),
    ).toBeInTheDocument();
    expect(screen.getByText("Pérez, Ana")).toBeInTheDocument();

    await usuario.click(
      screen.getByRole("button", { name: /confirmar importación/i }),
    );
    expect(await screen.findByText(/1 registro\(s\) importado\(s\)/i)).toBeInTheDocument();

    const llamada = espia.mock.calls.find(
      ([ruta, opciones]) =>
        ruta === "/api/establecimientos/est-1/importaciones/previsualizar" &&
        opciones?.method === "POST",
    );
    const formulario = llamada?.[1]?.body as FormData;
    expect(JSON.parse(String(formulario.get("mapeo")))).toEqual({
      run: "RUN",
      asignatura: "Ramo",
      nota: "Nota",
    });
  });

  it("no permite confirmar si hay filas inválidas", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async (ruta: string) => {
        const fija = rutasBase(ruta);
        if (fija) return fija;
        if (ruta === "/api/establecimientos/est-1/importaciones/previsualizar") {
          return json({
            columnas: ["RUN", "Ramo", "Nota"],
            total_filas: 2,
            validas: 1,
            invalidas: 1,
            filas: [FILA_VALIDA, FILA_INVALIDA],
          });
        }
        return json({}, 404);
      }),
    );
    renderizar();
    const usuario = userEvent.setup();

    await usuario.upload(
      await screen.findByLabelText(/archivo csv o xlsx/i),
      archivoCsv(),
    );
    await screen.findByText(/columnas detectadas/i);
    await usuario.click(screen.getByRole("button", { name: /previsualizar/i }));

    expect(await screen.findByText(/El RUN no es válido/i)).toBeInTheDocument();
    const boton = screen.getByRole("button", { name: /confirmar importación/i });
    await waitFor(() => expect(boton).toBeDisabled());
  });
});
