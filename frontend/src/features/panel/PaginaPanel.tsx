import { useQuery } from "@tanstack/react-query";
import type { ReactNode } from "react";

import { ErrorApi } from "../../shared/api/cliente";
import { obtenerSalud, obtenerVersion } from "../../shared/api/sistema";

function Insignia({ tono, children }: { tono: "ok" | "error" | "neutro"; children: ReactNode }) {
  return <span className={`insignia insignia--${tono}`}>{children}</span>;
}

function ErrorDeApi({ error }: { error: unknown }) {
  if (error instanceof ErrorApi) {
    return (
      <div className="alerta alerta--error" role="alert">
        <strong>{error.message}</strong>
        <span>{error.detalle}</span>
        {error.referencia ? <code>referencia: {error.referencia}</code> : null}
      </div>
    );
  }
  return (
    <div className="alerta alerta--error" role="alert">
      No se pudo consultar el estado del sistema.
    </div>
  );
}

export function PaginaPanel() {
  const salud = useQuery({ queryKey: ["salud"], queryFn: obtenerSalud });
  const version = useQuery({ queryKey: ["version"], queryFn: obtenerVersion });

  const actualizado = salud.dataUpdatedAt
    ? new Date(salud.dataUpdatedAt).toLocaleTimeString("es-CL")
    : "—";

  function actualizar() {
    void salud.refetch();
    void version.refetch();
  }

  const tono = salud.isPending ? "neutro" : salud.isError ? "error" : "ok";
  const texto = salud.isPending ? "Consultando" : salud.isError ? "Sin respuesta" : "Operativo";

  return (
    <div className="pagina__pila">
      <header className="pagina__cabecera">
        <div>
          <h2>Panel</h2>
          <p>Estado del sistema y módulos habilitados.</p>
        </div>
        <button
          type="button"
          className="boton boton--secundario"
          onClick={actualizar}
          disabled={salud.isFetching}
        >
          {salud.isFetching ? "Actualizando…" : "Actualizar"}
        </button>
      </header>

      <section className="rejilla">
        <article className="tarjeta">
          <header className="tarjeta__cabecera">
            <h3>Conexión con la API</h3>
            <Insignia tono={tono}>{texto}</Insignia>
          </header>

          {salud.isPending ? <p className="texto-tenue">Consultando /health…</p> : null}
          {salud.isError ? <ErrorDeApi error={salud.error} /> : null}

          {salud.data ? (
            <dl className="datos">
              <div>
                <dt>Servicio</dt>
                <dd>{salud.data.app}</dd>
              </div>
              <div>
                <dt>Versión</dt>
                <dd>{salud.data.version}</dd>
              </div>
              <div>
                <dt>Entorno</dt>
                <dd>{salud.data.environment}</dd>
              </div>
              <div>
                <dt>Última consulta</dt>
                <dd>{actualizado}</dd>
              </div>
            </dl>
          ) : null}
        </article>

        <article className="tarjeta">
          <header className="tarjeta__cabecera">
            <h3>Versión desplegada</h3>
            <Insignia tono={version.isError ? "error" : "neutro"}>/version</Insignia>
          </header>

          {version.isPending ? <p className="texto-tenue">Consultando…</p> : null}
          {version.isError ? <ErrorDeApi error={version.error} /> : null}

          {version.data ? (
            <dl className="datos">
              <div>
                <dt>Nombre</dt>
                <dd>{version.data.name}</dd>
              </div>
              <div>
                <dt>Versión</dt>
                <dd>{version.data.version}</dd>
              </div>
              <div>
                <dt>Entorno</dt>
                <dd>{version.data.environment}</dd>
              </div>
            </dl>
          ) : null}
        </article>
      </section>

      <section className="tarjeta">
        <h3>Alcance del sistema</h3>
        <p className="texto-tenue">
          PrismaPME articula la gestión estratégica del establecimiento con la operación
          diaria: estándares y PME, talleres y rúbricas, hitos DIA, convivencia formativa y
          expediente de cumplimiento.
        </p>
        <ul className="lista">
          <li>Establecimientos, año escolar y roles</li>
          <li>Catálogo de estándares y selección anual</li>
          <li>Talleres, instrumentos y validación UTP</li>
          <li>Ingesta Appoderado y comparativas</li>
          <li>Alertas, convivencia y entrevistas</li>
          <li>Evidencias y expediente exportable</li>
        </ul>
      </section>

      <section className="tarjeta tarjeta--aviso">
        <h3>Módulos en construcción</h3>
        <p>
          El acceso a datos reales, la selección de establecimiento y el resto de los módulos
          se habilitan en la Fase 1. La autenticación actual es simulada: cualquier correo
          válido con la clave <code>demo</code>.
        </p>
      </section>
    </div>
  );
}
