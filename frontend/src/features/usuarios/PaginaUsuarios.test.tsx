import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { ProveedorEstablecimiento } from "../nucleo/contextoEstablecimiento";
import { PaginaUsuarios } from "./PaginaUsuarios";

const ESTABLECIMIENTO = {
  id: "est-1",
  nombre: "Liceo Bicentenario",
  rut: null,
  activo: true,
  creado_en: "2026-12-14T10:00:00Z",
};

const USUARIO = {
  id: "u-1",
  nombre: "María Docente",
  correo: "maria@liceo.cl",
  activo: true,
  creado_en: "2026-12-14T10:00:00Z",
};

const ASIGNACION = {
  usuario_id: "u-2",
  nombre: "Pedro Director",
  correo: "pedro@liceo.cl",
  rol: "DIRECTOR",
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
        <PaginaUsuarios />
      </ProveedorEstablecimiento>
    </QueryClientProvider>,
  );
}

function fetchBase(extra?: (ruta: string, opciones?: RequestInit) => Response | null) {
  return vi.fn(async (ruta: string, opciones?: RequestInit) => {
    const especial = extra?.(ruta, opciones);
    if (especial) {
      return especial;
    }
    if (ruta === "/api/establecimientos") return json([ESTABLECIMIENTO]);
    if (ruta === "/api/usuarios") return json([USUARIO]);
    if (ruta === "/api/establecimientos/est-1/usuarios") return json([ASIGNACION]);
    return json({}, 404);
  });
}

beforeEach(() => {
  localStorage.clear();
});

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("PaginaUsuarios", () => {
  it("lista las cuentas y los roles del establecimiento", async () => {
    vi.stubGlobal("fetch", fetchBase());

    renderizar();

    expect(await screen.findByText("María Docente")).toBeInTheDocument();
    expect(await screen.findByText("pedro@liceo.cl")).toBeInTheDocument();
    expect(screen.getAllByText("DIRECTOR").length).toBeGreaterThan(0);
    expect(screen.getByText(/Roles en Liceo Bicentenario/)).toBeInTheDocument();
  });

  it("crea un usuario y envía los datos", async () => {
    const espia = fetchBase((ruta, opciones) => {
      if (ruta === "/api/usuarios" && opciones?.method === "POST") {
        return json({ ...USUARIO, id: "u-3", correo: "nuevo@liceo.cl" }, 201);
      }
      return null;
    });
    vi.stubGlobal("fetch", espia);
    renderizar();
    const usuario = userEvent.setup();

    await screen.findByText("María Docente");
    await usuario.type(screen.getByLabelText("Nombre"), "Nuevo Usuario");
    await usuario.type(screen.getByLabelText("Correo"), "nuevo@liceo.cl");
    await usuario.type(screen.getByLabelText("Clave inicial"), "nuevo12345");
    await usuario.click(screen.getByRole("button", { name: /crear usuario/i }));

    await waitFor(() => {
      const llamada = espia.mock.calls.find(
        ([ruta, opciones]) => ruta === "/api/usuarios" && opciones?.method === "POST",
      );
      expect(llamada).toBeDefined();
      expect(JSON.parse(String(llamada?.[1]?.body))).toEqual({
        nombre: "Nuevo Usuario",
        correo: "nuevo@liceo.cl",
        clave: "nuevo12345",
      });
    });
  });

  it("asigna un rol al usuario seleccionado", async () => {
    const espia = fetchBase((ruta, opciones) => {
      if (ruta.endsWith("/roles") && opciones?.method === "POST") {
        return new Response(null, { status: 204 });
      }
      return null;
    });
    vi.stubGlobal("fetch", espia);
    renderizar();
    const usuario = userEvent.setup();

    await screen.findByText("María Docente");
    await usuario.selectOptions(screen.getByLabelText("Usuario"), USUARIO.id);
    await usuario.selectOptions(screen.getByLabelText("Rol"), "UTP");
    await usuario.click(screen.getByRole("button", { name: /asignar rol/i }));

    await waitFor(() => {
      const llamada = espia.mock.calls.find(
        ([ruta, opciones]) =>
          String(ruta) === "/api/establecimientos/est-1/usuarios/u-1/roles" &&
          opciones?.method === "POST",
      );
      expect(llamada).toBeDefined();
      expect(JSON.parse(String(llamada?.[1]?.body))).toEqual({ rol: "UTP" });
    });
  });

  it("revoca un rol existente", async () => {
    const espia = fetchBase((ruta, opciones) => {
      if (String(ruta).includes("/roles/DIRECTOR") && opciones?.method === "DELETE") {
        return new Response(null, { status: 204 });
      }
      return null;
    });
    vi.stubGlobal("fetch", espia);
    renderizar();
    const usuario = userEvent.setup();

    await screen.findByText("pedro@liceo.cl");
    await usuario.click(screen.getByRole("button", { name: /revocar/i }));

    await waitFor(() => {
      expect(espia).toHaveBeenCalledWith(
        "/api/establecimientos/est-1/usuarios/u-2/roles/DIRECTOR",
        expect.objectContaining({ method: "DELETE" }),
      );
    });
  });
});
