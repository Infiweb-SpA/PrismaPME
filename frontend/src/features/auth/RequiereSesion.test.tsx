import { render, screen } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { olvidarSesion } from "../../shared/api/cliente";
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
  olvidarSesion();
});

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("RequiereSesion", () => {
  it("redirige al login cuando la cookie ya no sirve", async () => {
    const espia = vi.fn(async (_ruta: string, _opciones?: RequestInit) =>
      json({ title: "No autenticado" }, 401),
    );
    vi.stubGlobal("fetch", espia);

    renderizar();

    expect(await screen.findByText("Formulario de acceso")).toBeInTheDocument();
    expect(espia).toHaveBeenCalledTimes(1);
    expect(espia.mock.calls[0]?.[0]).toBe("/api/auth/refresh");
  });

  it("recupera la sesión con la cookie y muestra el contenido", async () => {
    const espia = vi.fn(async (ruta: string, _opciones?: RequestInit) => {
      if (ruta === "/api/auth/refresh") {
        return json({ access_token: "access-1" });
      }
      if (ruta === "/api/auth/yo") return json(USUARIO);
      return json({}, 404);
    });
    vi.stubGlobal("fetch", espia);

    renderizar();

    expect(await screen.findByText("Contenido privado")).toBeInTheDocument();
    const llamadaYo = espia.mock.calls.find(([ruta]) => ruta === "/api/auth/yo");
    const cabeceras = llamadaYo?.[1]?.headers as Headers;
    expect(cabeceras.get("Authorization")).toBe("Bearer access-1");
  });

  it("no deja rastro en localStorage", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async (ruta: string) =>
        ruta === "/api/auth/refresh"
          ? json({ access_token: "access-1" })
          : json(USUARIO),
      ),
    );

    renderizar();

    expect(await screen.findByText("Contenido privado")).toBeInTheDocument();
    expect(localStorage.length).toBe(0);
  });
});
