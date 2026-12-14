import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { olvidarSesion } from "../../shared/api/cliente";
import { ProveedorSesion } from "./contexto";
import { PaginaLogin } from "./PaginaLogin";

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

function sinCookie(login: (ruta: string, opciones?: RequestInit) => Response) {
  return vi.fn(async (ruta: string, opciones?: RequestInit) => {
    if (ruta === "/api/auth/refresh") {
      return json({ title: "No autenticado" }, 401);
    }
    return login(ruta, opciones);
  });
}

beforeEach(() => {
  localStorage.clear();
  olvidarSesion();
});

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("PaginaLogin", () => {
  it("rechaza un correo sin formato válido antes de llamar a la API", async () => {
    const espia = sinCookie(() => json({}, 404));
    vi.stubGlobal("fetch", espia);

    renderizar();
    await completar("no-es-correo", "demo1234");

    expect(await screen.findByRole("alert")).toHaveTextContent(/correo válido/i);
    expect(
      espia.mock.calls.some(([ruta]) => ruta === "/api/auth/login"),
    ).toBe(false);
  });

  it("muestra el mensaje del backend con credenciales incorrectas", async () => {
    vi.stubGlobal(
      "fetch",
      sinCookie(() =>
        json(
          {
            title: "No autenticado",
            detail: "Correo o clave incorrectos.",
            status: 401,
          },
          401,
        ),
      ),
    );

    renderizar();
    await completar("director@liceo.cl", "clave-mala");

    expect(await screen.findByRole("alert")).toHaveTextContent(
      /correo o clave incorrectos/i,
    );
  });

  it("entra al panel sin persistir tokens en localStorage", async () => {
    vi.stubGlobal(
      "fetch",
      sinCookie(() =>
        json({
          access_token: "access-1",
          refresh_token: "refresh-1",
          token_type: "bearer",
          expira_en: "2026-12-11T12:00:00Z",
          usuario: USUARIO,
        }),
      ),
    );

    renderizar();
    await completar("director@liceo.cl", "demo1234");

    expect(await screen.findByText("Panel privado")).toBeInTheDocument();
    expect(localStorage.length).toBe(0);
  });
});
