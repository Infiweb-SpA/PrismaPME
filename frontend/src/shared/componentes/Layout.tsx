import { NavLink, Outlet } from "react-router-dom";

import { useSesion } from "../../features/auth/contexto";

type Seccion = {
  etiqueta: string;
  ruta: string;
  disponible: boolean;
  fase?: string;
};

const SECCIONES: Seccion[] = [
  { etiqueta: "Panel", ruta: "/", disponible: true },
  { etiqueta: "Establecimientos", ruta: "/establecimientos", disponible: false, fase: "F1.1" },
  { etiqueta: "PME y estándares", ruta: "/pme", disponible: false, fase: "F2" },
  { etiqueta: "Talleres y rúbricas", ruta: "/talleres", disponible: false, fase: "F3" },
  { etiqueta: "DIA y comparativas", ruta: "/dia", disponible: false, fase: "F4" },
  { etiqueta: "Alertas y convivencia", ruta: "/alertas", disponible: false, fase: "F5" },
  { etiqueta: "Evidencias", ruta: "/evidencias", disponible: false, fase: "F6" },
];

export function Layout() {
  const { usuario, salir } = useSesion();

  return (
    <div className="app">
      <aside className="lateral">
        <div className="lateral__marca">
          <span className="lateral__logo" aria-hidden="true">
            P
          </span>
          <div>
            <strong>PrismaPME</strong>
            <small>Gestión PME</small>
          </div>
        </div>

        <nav className="lateral__nav" aria-label="Módulos">
          {SECCIONES.map((seccion) =>
            seccion.disponible ? (
              <NavLink
                key={seccion.ruta}
                to={seccion.ruta}
                end={seccion.ruta === "/"}
                className={({ isActive }) =>
                  isActive ? "nav__enlace nav__enlace--activo" : "nav__enlace"
                }
              >
                {seccion.etiqueta}
              </NavLink>
            ) : (
              <span
                key={seccion.ruta}
                className="nav__enlace nav__enlace--inactivo"
                aria-disabled="true"
                title={`Disponible en ${seccion.fase}`}
              >
                {seccion.etiqueta}
                <em className="nav__fase">{seccion.fase}</em>
              </span>
            ),
          )}
        </nav>

        <p className="lateral__pie">Fase 0 · Fundaciones</p>
      </aside>

      <div className="contenido">
        <header className="barra">
          <div>
            <p className="barra__saludo">Hola, {usuario?.nombre}</p>
            <p className="barra__rol">{usuario?.rol}</p>
          </div>
          <button type="button" className="boton boton--fantasma" onClick={salir}>
            Salir
          </button>
        </header>

        <main className="pagina">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
