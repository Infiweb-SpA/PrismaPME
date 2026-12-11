import { render, screen } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { ProveedorSesion } from "./contexto";
import { RequiereSesion } from "./RequiereSesion";

const USUARIO = { id: "u-1", nombre: "Director", correo: "director@liceo.cl" };

function json(cuerpo: unknown, estado = 200): Response {
  return new Response(JSON.stringify(cuerpo), {
    status: estado,
    headers: { "Content-Type": "application/json" },
  });
}

function renderizar() {
  return render(
    <ProveedorSesion>
      <MemoryRouter initialEntries={["/"]}>
        <Routes>
          <Route element={<RequiereSesion />}>
            <Route index element={<p>Contenido privado</p>} />
          </Route>
          <Route path="/login" element={<p>Formulario de acceso</p>} />
        </Routes>
      </MemoryRouter>
    </ProveedorSesion>,
  );
}

beforeEach(() => {
  localStorage.clear();
  vi.unstubAllGlobals();
});

describe("RequiereSesion", () => {
  it("redirige al login cuando no hay sesión guardada", async () => {
    const espia = vi.fn();
    vi.stubGlobal("fetch", espia);

    renderizar();

    expect(await screen.findByText("Formulario de acceso")).toBeInTheDocument();
    expect(espia).not.toHaveBeenCalled();
  });

  it("recupera la sesión desde el token y muestra el contenido", async () => {
    localStorage.setItem("prismapme.access", "access-1");
    localStorage.setItem("prismapme.refresh", "refresh-1");

    const espia = vi.fn(async (ruta: string, _opciones?: RequestInit) => {
      if (ruta === "/api/auth/yo") return json(USUARIO);
      return json({}, 404);
    });
    vi.stubGlobal("fetch", espia);

    renderizar();

    expect(await screen.findByText("Contenido privado")).toBeInTheDocument();
    const llamada = espia.mock.calls[0];
    const cabeceras = llamada?.[1]?.headers as Headers;
    expect(cabeceras.get("Authorization")).toBe("Bearer access-1");
  });

  it("limpia la sesión si el token ya no sirve", async () => {
    localStorage.setItem("prismapme.access", "access-vencido");
    localStorage.setItem("prismapme.refresh", "refresh-vencido");

    vi.stubGlobal(
      "fetch",
      vi.fn(async () =>
        json({ title: "No autenticado", detail: "Sesión expirada.", status: 401 }, 401),
      ),
    );

    renderizar();

    expect(await screen.findByText("Formulario de acceso")).toBeInTheDocument();
    expect(localStorage.getItem("prismapme.access")).toBeNull();
  });
});
