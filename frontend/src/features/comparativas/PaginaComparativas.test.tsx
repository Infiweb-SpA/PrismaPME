import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { ProveedorEstablecimiento } from "../nucleo/contextoEstablecimiento";
import { generarCsv } from "./exportar";
import { PaginaComparativas } from "./PaginaComparativas";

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
  run: "20400001-5",
  nombres: "Ana",
  apellidos: "Pérez",
  creado_en: "2026-12-14T11:00:00Z",
};
const ESTUDIANTE_2 = {
  ...ESTUDIANTE,
  id: "estu-2",
  run: "20400002-3",
  nombres: "Bruno",
  apellidos: "Soto",
};

const COMPARATIVA_ESTUDIANTE = {
  anio_escolar_id: "anio-1",
  estudiante_id: "estu-1",
  run: "20400001-5",
  nombres: "Ana",
  apellidos: "Pérez",
  curso_id: "curso-1",
  curso: "5° Básico A",
  hitos: [
    {
      hito: "INICIAL",
      con_resultado: true,
      puntaje_global: 50,
      indicadores: [
        { nombre: "Lectura", puntaje: 40 },
        { nombre: "Matemática", puntaje: 60 },
      ],
    },
    {
      hito: "INTERMEDIO",
      con_resultado: true,
      puntaje_global: 60,
      indicadores: [],
    },
    {
      hito: "FINAL",
      con_resultado: true,
      puntaje_global: 75,
      indicadores: [{ nombre: "Lectura", puntaje: 80 }],
    },
  ],
  tramos: [
    {
      desde: "INICIAL",
      hasta: "INTERMEDIO",
      variacion: 10,
      tendencia: "MEJORA",
    },
    {
      desde: "INTERMEDIO",
      hasta: "FINAL",
      variacion: 15,
      tendencia: "MEJORA",
    },
  ],
  variacion_total: 25,
  tendencia_total: "MEJORA",
  academico: {
    periodos: [
      {
        periodo: "Semestre 1",
        registros: 2,
        promedio_notas: 6,
        promedio_asistencia: 85,
      },
      {
        periodo: "Semestre 2",
        registros: 1,
        promedio_notas: 6,
        promedio_asistencia: 96,
      },
    ],
    promedio_notas: 6,
    promedio_asistencia: 88.67,
    registros: 3,
  },
  habilidades: { promedio_logro: 80, evaluaciones: 1 },
};

const HITOS_CURSO_A = [
  {
    hito: "INICIAL",
    con_resultado: 2,
    promedio_global: 60,
    minimo_global: 50,
    maximo_global: 70,
    distribucion: { bajo: 0, medio: 1, alto: 1 },
    indicadores: [{ nombre: "Lectura", promedio: 40, cantidad: 1 }],
  },
  {
    hito: "INTERMEDIO",
    con_resultado: 1,
    promedio_global: 60,
    minimo_global: 60,
    maximo_global: 60,
    distribucion: { bajo: 0, medio: 1, alto: 0 },
    indicadores: [],
  },
  {
    hito: "FINAL",
    con_resultado: 2,
    promedio_global: 70,
    minimo_global: 65,
    maximo_global: 75,
    distribucion: { bajo: 0, medio: 1, alto: 1 },
    indicadores: [],
  },
];

const CURSOS = [
  {
    curso_id: "curso-1",
    curso: "5° Básico A",
    nivel: "5° Básico",
    total_estudiantes: 2,
    hitos: HITOS_CURSO_A,
    academico: {
      registros: 4,
      promedio_notas: 5.5,
      promedio_asistencia: 86.5,
    },
    habilidades: { evaluaciones: 2, promedio_logro: 65 },
  },
  {
    curso_id: "curso-2",
    curso: "8° Básico A",
    nivel: "8° Básico",
    total_estudiantes: 1,
    hitos: [
      {
        ...HITOS_CURSO_A[0],
        promedio_global: 90,
        minimo_global: 90,
        maximo_global: 90,
        distribucion: { bajo: 0, medio: 0, alto: 1 },
        indicadores: [],
      },
    ],
    academico: {
      registros: 0,
      promedio_notas: null,
      promedio_asistencia: null,
    },
    habilidades: { evaluaciones: 0, promedio_logro: null },
  },
];

const NIVELES = [
  {
    nivel: "5° Básico",
    cursos: ["5° Básico A", "5° Básico B"],
    total_estudiantes: 3,
    hitos: HITOS_CURSO_A,
    academico: {
      registros: 5,
      promedio_notas: 5.7,
      promedio_asistencia: 89.2,
    },
    habilidades: { evaluaciones: 2, promedio_logro: 65 },
  },
  {
    nivel: "8° Básico",
    cursos: ["8° Básico A"],
    total_estudiantes: 1,
    hitos: [
      {
        ...HITOS_CURSO_A[0],
        promedio_global: 90,
        minimo_global: 90,
        maximo_global: 90,
        distribucion: { bajo: 0, medio: 0, alto: 1 },
        indicadores: [],
      },
    ],
    academico: {
      registros: 0,
      promedio_notas: null,
      promedio_asistencia: null,
    },
    habilidades: { evaluaciones: 0, promedio_logro: null },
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
        <PaginaComparativas />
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
  if (ruta.startsWith("/api/establecimientos/est-1/cursos?")) return json([CURSO]);
  if (ruta.startsWith("/api/establecimientos/est-1/estudiantes?")) {
    return json([ESTUDIANTE, ESTUDIANTE_2]);
  }
  return null;
}

describe("PaginaComparativas", () => {
  it("muestra la evolución del estudiante, cambia de indicador y exporta CSV", async () => {
    const espia = vi.fn(async (ruta: string) => {
      const fija = base(ruta);
      if (fija) return fija;
      if (ruta.startsWith("/api/establecimientos/est-1/comparativas/estudiante/")) {
        return json(COMPARATIVA_ESTUDIANTE);
      }
      return json({}, 404);
    });
    vi.stubGlobal("fetch", espia);
    const createObjectURL = vi.fn((_blob: Blob) => "blob:test");
    const revokeObjectURL = vi.fn();
    Object.defineProperty(URL, "createObjectURL", {
      value: createObjectURL,
      configurable: true,
    });
    Object.defineProperty(URL, "revokeObjectURL", {
      value: revokeObjectURL,
      configurable: true,
    });
    const click = vi
      .spyOn(HTMLAnchorElement.prototype, "click")
      .mockImplementation(() => {});
    renderizar();
    const usuario = userEvent.setup();

    expect(
      await screen.findByRole("img", { name: /Evolución DIA de Ana Pérez/i }),
    ).toBeInTheDocument();
    expect(screen.getByText("25")).toBeInTheDocument();
    expect(screen.getAllByText("Mejora").length).toBeGreaterThan(0);
    expect(screen.getAllByText("Pérez, Ana").length).toBeGreaterThan(0);
    expect(screen.getAllByText("Semestre 1").length).toBeGreaterThan(0);
    expect(screen.getByText("80%")).toBeInTheDocument();
    expect(
      espia.mock.calls.some(([ruta]) =>
        ruta.startsWith(
          "/api/establecimientos/est-1/comparativas/estudiante/estu-1?anio_escolar_id=anio-1",
        ),
      ),
    ).toBe(true);

    await usuario.selectOptions(screen.getByLabelText("Indicador DIA"), "Lectura");
    expect(screen.getByText("Lectura", { selector: ".grafica__leyenda-item" })).toBeInTheDocument();

    await usuario.click(
      screen.getByRole("button", { name: /Exportar estudiante CSV/i }),
    );
    expect(click).toHaveBeenCalled();
    const enlace = click.mock.instances[0] as HTMLAnchorElement;
    expect(enlace.download).toBe("comparativa-estudiante-20400001-5.csv");
    const blob = createObjectURL.mock.calls[0][0];
    const contenido = await blob.text();
    expect(contenido).toContain("Inicial;true;50;Lectura: 40 | Matemática: 60");
    expect(contenido).toContain("Variación total;25;Tendencia;Mejora");
    expect(revokeObjectURL).toHaveBeenCalledWith("blob:test");
  });

  it("compara cursos con filtros de métrica e hito y exporta", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async (ruta: string) => {
        const fija = base(ruta);
        if (fija) return fija;
        if (ruta.startsWith("/api/establecimientos/est-1/comparativas/estudiante/")) {
          return json(COMPARATIVA_ESTUDIANTE);
        }
        if (ruta.startsWith("/api/establecimientos/est-1/comparativas/cursos")) {
          return json(CURSOS);
        }
        return json({}, 404);
      }),
    );
    const createObjectURL = vi.fn((_blob: Blob) => "blob:cursos");
    Object.defineProperty(URL, "createObjectURL", {
      value: createObjectURL,
      configurable: true,
    });
    Object.defineProperty(URL, "revokeObjectURL", {
      value: vi.fn(),
      configurable: true,
    });
    const click = vi
      .spyOn(HTMLAnchorElement.prototype, "click")
      .mockImplementation(() => {});
    renderizar();
    const usuario = userEvent.setup();

    await usuario.click(
      await screen.findByRole("tab", { name: "Curso vs. curso" }),
    );
    expect(
      await screen.findByRole("img", {
        name: /Curso vs\. curso · Promedio DIA global · Inicial/i,
      }),
    ).toBeInTheDocument();
    expect(screen.getAllByText("8° Básico A").length).toBeGreaterThan(0);
    expect(screen.getAllByText("B: 0 · M: 1 · A: 1").length).toBeGreaterThan(0);
    expect(screen.getAllByText("—").length).toBeGreaterThan(0);

    await usuario.selectOptions(screen.getByLabelText("Métrica"), "notas");
    expect(
      screen.getByRole("img", { name: /Curso vs\. curso · Promedio de notas/i }),
    ).toBeInTheDocument();
    await usuario.selectOptions(screen.getByLabelText("Hito DIA"), "FINAL");
    await usuario.click(
      screen.getByRole("button", { name: /Exportar cursos CSV/i }),
    );
    expect(click).toHaveBeenCalled();
    const enlace = click.mock.instances[0] as HTMLAnchorElement;
    expect(enlace.download).toBe("comparativa-cursos.csv");
    const contenido = await createObjectURL.mock.calls[0][0].text();
    expect(contenido).toContain(
      "5° Básico A;5° Básico;2;60;60;70;5.5;86.5;65;B: 0 · M: 1 · A: 1",
    );
  });

  it("compara niveles con filtros y exporta", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async (ruta: string) => {
        const fija = base(ruta);
        if (fija) return fija;
        if (ruta.startsWith("/api/establecimientos/est-1/comparativas/estudiante/")) {
          return json(COMPARATIVA_ESTUDIANTE);
        }
        if (ruta.startsWith("/api/establecimientos/est-1/comparativas/niveles")) {
          return json(NIVELES);
        }
        return json({}, 404);
      }),
    );
    const createObjectURL = vi.fn((_blob: Blob) => "blob:niveles");
    Object.defineProperty(URL, "createObjectURL", {
      value: createObjectURL,
      configurable: true,
    });
    Object.defineProperty(URL, "revokeObjectURL", {
      value: vi.fn(),
      configurable: true,
    });
    const click = vi
      .spyOn(HTMLAnchorElement.prototype, "click")
      .mockImplementation(() => {});
    renderizar();
    const usuario = userEvent.setup();

    await usuario.click(
      await screen.findByRole("tab", { name: "Nivel vs. nivel" }),
    );
    expect(
      await screen.findByRole("img", {
        name: /Nivel vs\. nivel · Promedio DIA global · Inicial/i,
      }),
    ).toBeInTheDocument();
    expect(screen.getByText("5° Básico A, 5° Básico B")).toBeInTheDocument();
    await usuario.selectOptions(screen.getByLabelText("Métrica"), "asistencia");
    expect(
      screen.getByRole("img", { name: /Nivel vs\. nivel · Asistencia \(%\)/i }),
    ).toBeInTheDocument();
    await usuario.click(
      screen.getByRole("button", { name: /Exportar niveles CSV/i }),
    );
    const enlace = click.mock.instances[0] as HTMLAnchorElement;
    expect(enlace.download).toBe("comparativa-niveles.csv");
    const contenido = await createObjectURL.mock.calls[0][0].text();
    expect(contenido).toContain(
      "5° Básico;5° Básico A | 5° Básico B;3;60;60;70;5.7;89.2;65;B: 0 · M: 1 · A: 1",
    );
  });

  it("muestra error de estudiante, estados vacíos y filtra por curso", async () => {
    const espia = vi.fn(async (ruta: string) => {
      const fija = base(ruta);
      if (fija) return fija;
      if (ruta.startsWith("/api/establecimientos/est-1/comparativas/estudiante/estu-1")) {
        return json(
          {
            type: "about:blank",
            title: "No encontrado",
            status: 404,
            detail: "El estudiante no existe en el año escolar indicado.",
          },
          404,
        );
      }
      if (ruta.startsWith("/api/establecimientos/est-1/comparativas/estudiante/estu-2")) {
        return json({
          ...COMPARATIVA_ESTUDIANTE,
          estudiante_id: "estu-2",
          run: "20400002-3",
          nombres: "Bruno",
          apellidos: "Soto",
          hitos: COMPARATIVA_ESTUDIANTE.hitos.map((hito) => ({
            ...hito,
            con_resultado: false,
            puntaje_global: null,
            indicadores: [],
          })),
          tramos: [],
          variacion_total: null,
          tendencia_total: "SIN_DATOS",
          academico: {
            periodos: [],
            promedio_notas: null,
            promedio_asistencia: null,
            registros: 0,
          },
          habilidades: { promedio_logro: null, evaluaciones: 0 },
        });
      }
      if (ruta.startsWith("/api/establecimientos/est-1/comparativas/cursos")) {
        return json([]);
      }
      if (ruta.startsWith("/api/establecimientos/est-1/comparativas/niveles")) {
        return json([]);
      }
      return json({}, 404);
    });
    vi.stubGlobal("fetch", espia);
    renderizar();
    const usuario = userEvent.setup();

    expect(
      await screen.findByText(/El estudiante no existe en el año escolar indicado/i),
    ).toBeInTheDocument();

    await waitFor(() =>
      expect(screen.getByLabelText("Estudiante")).toBeInTheDocument(),
    );
    const selectorCurso = screen.getByLabelText("Curso");
    await usuario.selectOptions(selectorCurso, "curso-1");
    expect(selectorCurso).toHaveValue("curso-1");

    await usuario.selectOptions(screen.getByLabelText("Estudiante"), "estu-2");
    expect(
      await screen.findByText(/Sin datos para graficar/i),
    ).toBeInTheDocument();
    expect(screen.getByText("Sin datos")).toBeInTheDocument();

    await usuario.click(screen.getByRole("tab", { name: "Curso vs. curso" }));
    expect(await screen.findByText(/Sin datos para graficar/i)).toBeInTheDocument();
    await usuario.click(screen.getByRole("tab", { name: "Nivel vs. nivel" }));
    expect(await screen.findByText(/Sin datos para graficar/i)).toBeInTheDocument();
  });

  it("genera CSV escapando celdas especiales", () => {
    const csv = generarCsv([
      ["Nombre", "Valor"],
      ['Dice "hola"; sí', null],
    ]);
    expect(csv).toBe('\ufeffNombre;Valor\r\n"Dice ""hola""; sí";\r\n');
  });
});
