import { render, screen } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { beforeEach, describe, expect, it } from "vitest";

import { ProveedorSesion, type Usuario } from "./contexto";
import { RequiereSesion } from "./RequiereSesion";

const CLAVE_ALMACEN = "prismapme.sesion";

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
});

describe("RequiereSesion", () => {
  it("redirige al login cuando no hay sesión", async () => {
    renderizar();

    expect(await screen.findByText("Formulario de acceso")).toBeInTheDocument();
  });

  it("muestra el contenido cuando hay una sesión guardada", async () => {
    const usuario: Usuario = {
      nombre: "ana",
      correo: "ana@liceo.cl",
      rol: "Administrador",
    };
    localStorage.setItem(CLAVE_ALMACEN, JSON.stringify(usuario));

    renderizar();

    expect(await screen.findByText("Contenido privado")).toBeInTheDocument();
  });
});
