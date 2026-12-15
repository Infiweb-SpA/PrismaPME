import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useEffect, useState } from "react";

import { ErrorApi } from "../../shared/api/cliente";
import { listarCursos } from "../academico/api";
import { listarAnios } from "../nucleo/api";
import { useEstablecimiento } from "../nucleo/contextoEstablecimiento";
import {
  actualizarEstadoAlerta,
  DESTINATARIOS_ALERTA,
  ESTADOS_ALERTA,
  generarAlertas,
  listarAlertas,
  TIPOS_ALERTA,
  type DestinatarioAlerta,
  type EstadoAlerta,
  type TipoAlerta,
} from "./api";

function mensajeDeError(error: unknown): string | null {
  if (!error) return null;
  if (error instanceof ErrorApi) return `${error.message}. ${error.detalle}`;
  return error instanceof Error ? error.message : "Ocurrió un error inesperado.";
}

function AlertaError({ error }: { error: unknown }) {
  const mensaje = mensajeDeError(error);
  if (!mensaje) return null;
  return (
    <p className="alerta alerta--error" role="alert">
      {mensaje}
    </p>
  );
}

function etiquetaTipo(tipo: TipoAlerta): string {
  return TIPOS_ALERTA.find((item) => item.valor === tipo)?.etiqueta ?? tipo;
}

function etiquetaDestinatario(destinatario: DestinatarioAlerta): string {
  return (
    DESTINATARIOS_ALERTA.find((item) => item.valor === destinatario)
      ?.etiqueta ?? destinatario
  );
}

function numero(valor: number): string {
  return Number.isInteger(valor) ? String(valor) : valor.toFixed(2);
}

export function PaginaAlertas() {
  const consultas = useQueryClient();
  const { seleccionado } = useEstablecimiento();
  const establecimientoId = seleccionado?.id ?? "";

  const anios = useQuery({
    queryKey: ["anios", establecimientoId],
    queryFn: () => listarAnios(establecimientoId),
    enabled: Boolean(seleccionado),
  });
  const [anioId, setAnioId] = useState("");
  useEffect(() => {
    if (anioId || !anios.data?.length) return;
    const activo = anios.data.find((item) => item.estado === "ACTIVO");
    setAnioId(activo?.id ?? anios.data[0].id);
  }, [anios.data, anioId]);
  const anio = anios.data?.find((item) => item.id === anioId) ?? null;
  const soloLectura = anio?.estado === "CERRADO";

  const cursos = useQuery({
    queryKey: ["cursos", establecimientoId, anioId],
    queryFn: () => listarCursos(establecimientoId, anioId),
    enabled: Boolean(seleccionado && anioId),
  });

  const [tipoFiltro, setTipoFiltro] = useState<TipoAlerta | "">("");
  const [destinatarioFiltro, setDestinatarioFiltro] =
    useState<DestinatarioAlerta | "">("");
  const [estadoFiltro, setEstadoFiltro] = useState<EstadoAlerta | "">("");
  const [cursoFiltro, setCursoFiltro] = useState("");

  const alertas = useQuery({
    queryKey: [
      "alertas",
      establecimientoId,
      anioId,
      tipoFiltro,
      destinatarioFiltro,
      estadoFiltro,
      cursoFiltro,
    ],
    queryFn: () =>
      listarAlertas(establecimientoId, anioId, {
        tipo: tipoFiltro || undefined,
        destinatario: destinatarioFiltro || undefined,
        estado: estadoFiltro || undefined,
        cursoId: cursoFiltro || undefined,
      }),
    enabled: Boolean(seleccionado && anioId),
  });

  function refrescar() {
    return consultas.invalidateQueries({
      queryKey: ["alertas", establecimientoId, anioId],
    });
  }

  const generar = useMutation({
    mutationFn: () => generarAlertas(establecimientoId, anioId),
    onSuccess: refrescar,
  });

  const cambiarEstado = useMutation({
    mutationFn: (datos: { alertaId: string; estado: EstadoAlerta }) =>
      actualizarEstadoAlerta(establecimientoId, datos.alertaId, datos.estado),
    onSuccess: refrescar,
  });

  const lista = alertas.data ?? [];

  return (
    <div className="pagina__pila">
      <header className="pagina__cabecera">
        <div>
          <h2>Alertas</h2>
          <p>
            Motor de reglas: evalúa las reglas activas del año sobre
            Appoderado, hitos DIA y logro en talleres, sin duplicar alertas.
          </p>
        </div>
      </header>

      {!seleccionado ? (
        <p className="texto-tenue">Selecciona un establecimiento en la cabecera.</p>
      ) : (
        <>
          <section className="tarjeta">
            <div className="rejilla rejilla--dos">
              <label className="campo">
                <span>Año escolar</span>
                <select
                  value={anioId}
                  onChange={(evento) => setAnioId(evento.target.value)}
                >
                  {(anios.data ?? []).map((item) => (
                    <option key={item.id} value={item.id}>
                      {item.nombre}
                      {item.estado === "CERRADO" ? " (cerrado)" : ""}
                    </option>
                  ))}
                </select>
              </label>
              <label className="campo">
                <span>Curso</span>
                <select
                  value={cursoFiltro}
                  onChange={(evento) => setCursoFiltro(evento.target.value)}
                >
                  <option value="">Todos los cursos</option>
                  {(cursos.data ?? []).map((curso) => (
                    <option key={curso.id} value={curso.id}>
                      {curso.nombre}
                    </option>
                  ))}
                </select>
              </label>
              <label className="campo">
                <span>Filtrar por tipo</span>
                <select
                  value={tipoFiltro}
                  onChange={(evento) =>
                    setTipoFiltro(evento.target.value as TipoAlerta | "")
                  }
                >
                  <option value="">Todos los tipos</option>
                  {TIPOS_ALERTA.map((item) => (
                    <option key={item.valor} value={item.valor}>
                      {item.etiqueta}
                    </option>
                  ))}
                </select>
              </label>
              <label className="campo">
                <span>Filtrar por destinatario</span>
                <select
                  value={destinatarioFiltro}
                  onChange={(evento) =>
                    setDestinatarioFiltro(
                      evento.target.value as DestinatarioAlerta | "",
                    )
                  }
                >
                  <option value="">Todos los destinatarios</option>
                  {DESTINATARIOS_ALERTA.map((item) => (
                    <option key={item.valor} value={item.valor}>
                      {item.etiqueta}
                    </option>
                  ))}
                </select>
              </label>
              <label className="campo">
                <span>Filtrar por estado</span>
                <select
                  value={estadoFiltro}
                  onChange={(evento) =>
                    setEstadoFiltro(evento.target.value as EstadoAlerta | "")
                  }
                >
                  <option value="">Todos los estados</option>
                  {ESTADOS_ALERTA.map((item) => (
                    <option key={item.valor} value={item.valor}>
                      {item.etiqueta}
                    </option>
                  ))}
                </select>
              </label>
              <div className="campo">
                <span>Evaluación</span>
                <button
                  type="button"
                  className="boton boton--primario"
                  disabled={soloLectura || generar.isPending}
                  onClick={() => generar.mutate()}
                >
                  Generar alertas
                </button>
              </div>
            </div>
            {soloLectura ? (
              <p className="alerta alerta--info" role="status">
                El año escolar está cerrado: las alertas son de solo lectura.
              </p>
            ) : null}
            <AlertaError error={generar.error} />
            {generar.data ? (
              <p className="alerta alerta--info" role="status">
                {generar.data.reglas_evaluadas} regla(s) evaluada(s):{" "}
                {generar.data.alertas_creadas} alerta(s) nueva(s) y{" "}
                {generar.data.alertas_omitidas} omitida(s) por duplicado.
              </p>
            ) : null}
          </section>

          <section className="tarjeta">
            <h3>Alertas del año</h3>
            <AlertaError error={alertas.error} />
            <AlertaError error={cambiarEstado.error} />
            {lista.length === 0 ? (
              <p className="texto-tenue">
                No hay alertas para los filtros seleccionados.
              </p>
            ) : (
              <table className="tabla">
                <thead>
                  <tr>
                    <th>Estudiante</th>
                    <th>Curso</th>
                    <th>Tipo</th>
                    <th>Período</th>
                    <th>Valor</th>
                    <th>Destinatario</th>
                    <th>Estado</th>
                    <th>Detalle</th>
                  </tr>
                </thead>
                <tbody>
                  {lista.map((alerta) => (
                    <tr key={alerta.id}>
                      <td>
                        <strong>
                          {alerta.apellidos}, {alerta.nombres}
                        </strong>
                        <div className="texto-tenue">{alerta.run}</div>
                      </td>
                      <td>{alerta.curso}</td>
                      <td>{etiquetaTipo(alerta.tipo)}</td>
                      <td>{alerta.periodo}</td>
                      <td>{numero(alerta.valor)}</td>
                      <td>{etiquetaDestinatario(alerta.destinatario)}</td>
                      <td>
                        <select
                          aria-label={`Estado de la alerta de ${alerta.apellidos}, ${alerta.nombres} en ${alerta.periodo}`}
                          value={alerta.estado}
                          disabled={soloLectura || cambiarEstado.isPending}
                          onChange={(evento) =>
                            cambiarEstado.mutate({
                              alertaId: alerta.id,
                              estado: evento.target.value as EstadoAlerta,
                            })
                          }
                        >
                          {ESTADOS_ALERTA.map((item) => (
                            <option key={item.valor} value={item.valor}>
                              {item.etiqueta}
                            </option>
                          ))}
                        </select>
                      </td>
                      <td>
                        <div>{alerta.mensaje}</div>
                        {alerta.sugerencia ? (
                          <div className="texto-tenue">{alerta.sugerencia}</div>
                        ) : null}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </section>
        </>
      )}
    </div>
  );
}
