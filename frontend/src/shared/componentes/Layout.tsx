import { useQuery } from "@tanstack/react-query";
import { NavLink, Outlet } from "react-router-dom";

import { useSesion } from "../../features/auth/contexto";
import { listarAnios } from "../../features/nucleo/api";
import { useEstablecimiento } from "../../features/nucleo/contextoEstablecimiento";

type Seccion = {
  etiqueta: string;
  ruta: string;
  disponible: boolean;
  fase?: string;
};

const SECCIONES: Seccion[] = [
  { etiqueta: "Panel", ruta: "/", disponible: true },
  { etiqueta: "Establecimientos", ruta: "/establecimientos", disponible: true },
  { etiqueta: "Usuarios", ruta: "/usuarios", disponible: true },
  { etiqueta: "Accesos públicos", ruta: "/accesos", disponible: true },
  { etiqueta: "Cursos", ruta: "/cursos", disponible: true },
  { etiqueta: "Estudiantes", ruta: "/estudiantes", disponible: true },
  { etiqueta: "Apoderados", ruta: "/apoderados", disponible: true },
  { etiqueta: "PME y estándares", ruta: "/pme", disponible: true },
  { etiqueta: "Acciones PME", ruta: "/acciones", disponible: true },
  { etiqueta: "Planes locales", ruta: "/planes", disponible: true },
  { etiqueta: "Talleres y salidas", ruta: "/talleres", disponible: true },
  { etiqueta: "Instrumentos", ruta: "/instrumentos", disponible: true },
  { etiqueta: "Evaluaciones", ruta: "/evaluaciones", disponible: true },
  { etiqueta: "Importación Appoderado", ruta: "/importaciones", disponible: true },
  { etiqueta: "Hitos DIA", ruta: "/dia", disponible: true },
  { etiqueta: "Comparativas", ruta: "/comparativas", disponible: true },
  { etiqueta: "Alertas", ruta: "/alertas", disponible: true },
  { etiqueta: "Reglas de alerta", ruta: "/reglas-alerta", disponible: true },
  { etiqueta: "Psicosocial", ruta: "/psicosocial", disponible: true },
  { etiqueta: "Evidencias", ruta: "/evidencias", disponible: false, fase: "F6" },
];

export function Layout() {
  const { usuario, salir } = useSesion();
  const { establecimientos, seleccionado, seleccionar } = useEstablecimiento();

  const anios = useQuery({
    queryKey: ["anios", seleccionado?.id],
    queryFn: () => listarAnios(seleccionado?.id ?? ""),
    enabled: Boolean(seleccionado),
  });
  const anioActivo = anios.data?.find((anio) => anio.estado === "ACTIVO");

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

        <p className="lateral__pie">Fase 2 · Catálogo PME y planes locales</p>
      </aside>

      <div className="contenido">
        <header className="barra">
          <div className="barra__grupo">
            <div>
              <p className="barra__saludo">Hola, {usuario?.nombre}</p>
              <p className="barra__rol">{usuario?.correo}</p>
            </div>
          </div>

          <div className="barra__grupo barra__grupo--derecha">
            {establecimientos.length > 0 ? (
              <>
                <label className="selector">
                  <span>Establecimiento</span>
                  <select
                    value={seleccionado?.id ?? ""}
                    onChange={(evento) => seleccionar(evento.target.value)}
                  >
                    {establecimientos.map((establecimiento) => (
                      <option key={establecimiento.id} value={establecimiento.id}>
                        {establecimiento.nombre}
                      </option>
                    ))}
                  </select>
                </label>
                <span className="anio-activo">
                  Año activo: <strong>{anioActivo?.nombre ?? "sin activar"}</strong>
                </span>
              </>
            ) : null}

            <button type="button" className="boton boton--fantasma" onClick={salir}>
              Salir
            </button>
          </div>
        </header>

        <main className="pagina">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
