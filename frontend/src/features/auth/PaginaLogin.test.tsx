import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { beforeEach, describe, expect, it } from "vitest";

import { ProveedorSesion } from "./contexto";
import { PaginaLogin } from "./PaginaLogin";

function renderizar() {
  return render(
    <ProveedorSesion>
      <MemoryRouter initialEntries={["/login"]}>
        <Routes>
          <Route path="/login" element={<PaginaLogin />} />
          <Route path="/" element={<p>Panel privado</p>} />
        </Routes>
      </MemoryRouter>
    </ProveedorSesion>,
  );
}

async function completar(correo: string, clave: string) {
  const usuario = userEvent.setup();
  await usuario.type(screen.getByLabelText(/correo/i), correo);
  await usuario.type(screen.getByLabelText(/contraseña/i), clave);
  await usuario.click(screen.getByRole("button", { name: /ingresar/i }));
}

beforeEach(() => {
  localStorage.clear();
});

describe("PaginaLogin", () => {
  it("rechaza un correo sin formato válido", async () => {
    renderizar();

    await completar("no-es-correo", "demo");

    expect(await screen.findByRole("alert")).toHaveTextContent(/correo válido/i);
  });

  it("rechaza una clave distinta de la de demostración", async () => {
    renderizar();

    await completar("director@liceo.cl", "otra-clave");

    expect(await screen.findByRole("alert")).toHaveTextContent(/demo/i);
  });

  it("entra y navega al panel con las credenciales de demostración", async () => {
    renderizar();

    await completar("director@liceo.cl", "demo");

    expect(await screen.findByText("Panel privado")).toBeInTheDocument();
  });
});
