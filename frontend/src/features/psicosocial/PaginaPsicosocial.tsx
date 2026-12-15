import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useEffect, useState, type FormEvent } from "react";

import { ErrorApi } from "../../shared/api/cliente";
import { listarEstudiantes } from "../academico/api";
import { listarAnios } from "../nucleo/api";
import { useEstablecimiento } from "../nucleo/contextoEstablecimiento";
import {
  actualizarEstadoDerivacion,
  crearDerivacion,
  crearSeguimientoPsicosocial,
  ESTADOS_DERIVACION,
  guardarFichaPsicosocial,
  listarDerivaciones,
  obtenerDerivacion,
  type DerivacionResumen,
  type EstadoDerivacion,
} from "./api";

const SIGUIENTES: Record<EstadoDerivacion, EstadoDerivacion[]> = {
  PENDIENTE: ["PENDIENTE", "EN_SEGUIMIENTO", "CERRADA"],
  EN_SEGUIMIENTO: ["EN_SEGUIMIENTO", "CERRADA"],
  CERRADA: ["CERRADA"],
};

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

function etiquetaEstado(estado: EstadoDerivacion): string {
  return (
    ESTADOS_DERIVACION.find((item) => item.valor === estado)?.etiqueta ?? estado
  );
}

export function PaginaPsicosocial() {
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

  const estudiantes = useQuery({
    queryKey: ["estudiantes-psicosocial", establecimientoId, anioId],
    queryFn: () => listarEstudiantes(establecimientoId, anioId),
    enabled: Boolean(seleccionado && anioId),
  });
  const listaEstudiantes = estudiantes.data ?? [];
  const [estudianteId, setEstudianteId] = useState("");
  useEffect(() => {
    if (listaEstudiantes.some((item) => item.id === estudianteId)) return;
    setEstudianteId(listaEstudiantes[0]?.id ?? "");
  }, [listaEstudiantes, estudianteId]);

  const [estadoFiltro, setEstadoFiltro] = useState<EstadoDerivacion | "">("");
  const derivaciones = useQuery({
    queryKey: ["derivaciones", establecimientoId, anioId, estadoFiltro],
    queryFn: () =>
      listarDerivaciones(establecimientoId, anioId, {
        estado: estadoFiltro || undefined,
      }),
    enabled: Boolean(seleccionado && anioId),
  });

  const [motivo, setMotivo] = useState("");
  const [seleccionadaId, setSeleccionadaId] = useState<string | null>(null);
  const detalle = useQuery({
    queryKey: ["derivacion", establecimientoId, seleccionadaId],
    queryFn: () =>
      obtenerDerivacion(establecimientoId, seleccionadaId ?? ""),
    enabled: Boolean(seleccionado && seleccionadaId),
  });

  const [antecedentes, setAntecedentes] = useState("");
  const [observaciones, setObservaciones] = useState("");
  const [planIntervencion, setPlanIntervencion] = useState("");
  const [fechaSeguimiento, setFechaSeguimiento] = useState("");
  const [descripcionSeguimiento, setDescripcionSeguimiento] = useState("");

  useEffect(() => {
    if (!detalle.data) return;
    setAntecedentes(detalle.data.ficha?.antecedentes ?? "");
    setObservaciones(detalle.data.ficha?.observaciones ?? "");
    setPlanIntervencion(detalle.data.ficha?.plan_intervencion ?? "");
  }, [detalle.data]);

  function invalidarLista() {
    return consultas.invalidateQueries({
      queryKey: ["derivaciones", establecimientoId, anioId],
    });
  }

  function invalidarDetalle() {
    if (!seleccionadaId) return Promise.resolve();
    return consultas.invalidateQueries({
      queryKey: ["derivacion", establecimientoId, seleccionadaId],
    });
  }

  const crear = useMutation({
    mutationFn: () =>
      crearDerivacion(establecimientoId, {
        anio_escolar_id: anioId,
        estudiante_id: estudianteId,
        motivo,
      }),
    onSuccess: async (creada) => {
      setMotivo("");
      setSeleccionadaId(creada.id);
      await invalidarLista();
    },
  });

  const cambiarEstado = useMutation({
    mutationFn: (estado: EstadoDerivacion) =>
      actualizarEstadoDerivacion(
        establecimientoId,
        seleccionadaId ?? "",
        estado,
      ),
    onSuccess: async () => {
      await Promise.all([invalidarLista(), invalidarDetalle()]);
    },
  });

  const guardarFicha = useMutation({
    mutationFn: () =>
      guardarFichaPsicosocial(establecimientoId, seleccionadaId ?? "", {
        antecedentes,
        observaciones,
        plan_intervencion: planIntervencion,
      }),
    onSuccess: invalidarDetalle,
  });

  const agregarSeguimiento = useMutation({
    mutationFn: () =>
      crearSeguimientoPsicosocial(establecimientoId, seleccionadaId ?? "", {
        fecha: fechaSeguimiento || null,
        descripcion: descripcionSeguimiento,
      }),
    onSuccess: async () => {
      setFechaSeguimiento("");
      setDescripcionSeguimiento("");
      await invalidarDetalle();
    },
  });

  function alCrear(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault();
    crear.mutate();
  }

  function alGuardarFicha(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault();
    guardarFicha.mutate();
  }

  function alAgregarSeguimiento(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault();
    agregarSeguimiento.mutate();
  }

  const lista: DerivacionResumen[] = derivaciones.data ?? [];
  const fichaActual = detalle.data ?? null;

  return (
    <div className="pagina__pila">
      <header className="pagina__cabecera">
        <div>
          <h2>Psicosocial</h2>
          <p>
            Derivaciones y seguimiento con acceso restringido a{" "}
            <strong>psicosocial.leer/editar</strong>. Los textos clínicos se
            cifran en reposo y cada lectura de ficha queda auditada.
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
                  onChange={(evento) => {
                    setAnioId(evento.target.value);
                    setSeleccionadaId(null);
                  }}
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
                <span>Filtrar por estado</span>
                <select
                  value={estadoFiltro}
                  onChange={(evento) =>
                    setEstadoFiltro(evento.target.value as EstadoDerivacion | "")
                  }
                >
                  <option value="">Todos los estados</option>
                  {ESTADOS_DERIVACION.map((item) => (
                    <option key={item.valor} value={item.valor}>
                      {item.etiqueta}
                    </option>
                  ))}
                </select>
              </label>
            </div>
            {soloLectura ? (
              <p className="alerta alerta--info" role="status">
                El año escolar está cerrado: la ficha y los seguimientos son de solo lectura.
              </p>
            ) : null}
          </section>

          <section className="tarjeta">
            <h3>Nueva derivación</h3>
            <form onSubmit={alCrear} className="pagina__pila">
              <div className="rejilla rejilla--dos">
                <label className="campo">
                  <span>Estudiante</span>
                  <select
                    value={estudianteId}
                    onChange={(evento) => setEstudianteId(evento.target.value)}
                  >
                    {listaEstudiantes.map((estudiante) => (
                      <option key={estudiante.id} value={estudiante.id}>
                        {estudiante.apellidos}, {estudiante.nombres} ({estudiante.run})
                      </option>
                    ))}
                  </select>
                </label>
                <label className="campo">
                  <span>Motivo de la derivación</span>
                  <textarea
                    rows={2}
                    value={motivo}
                    onChange={(evento) => setMotivo(evento.target.value)}
                    placeholder="Motivo confidencial de la derivación"
                  />
                </label>
              </div>
              <AlertaError error={crear.error} />
              <div className="tabla__acciones">
                <button
                  type="submit"
                  className="boton boton--primario"
                  disabled={soloLectura || crear.isPending || !estudianteId}
                >
                  Crear derivación
                </button>
              </div>
            </form>
          </section>

          <section className="tarjeta">
            <h3>Derivaciones del año</h3>
            <AlertaError error={derivaciones.error} />
            {lista.length === 0 ? (
              <p className="texto-tenue">
                No hay derivaciones para los filtros seleccionados.
              </p>
            ) : (
              <table className="tabla">
                <thead>
                  <tr>
                    <th>Estudiante</th>
                    <th>Curso</th>
                    <th>Estado</th>
                    <th>Creada</th>
                    <th>Acciones</th>
                  </tr>
                </thead>
                <tbody>
                  {lista.map((derivacion) => (
                    <tr key={derivacion.id}>
                      <td>
                        <strong>
                          {derivacion.apellidos}, {derivacion.nombres}
                        </strong>
                        <div className="texto-tenue">{derivacion.run}</div>
                      </td>
                      <td>{derivacion.curso}</td>
                      <td>
                        <span className="insignia insignia--activo">
                          {etiquetaEstado(derivacion.estado)}
                        </span>
                      </td>
                      <td>
                        {new Date(derivacion.creado_en).toLocaleDateString("es-CL")}
                      </td>
                      <td className="tabla__acciones">
                        <button
                          type="button"
                          className="boton boton--mini"
                          onClick={() => setSeleccionadaId(derivacion.id)}
                        >
                          Ver ficha
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </section>

          {seleccionadaId ? (
            <section className="tarjeta">
              <div className="cabecera-grafica">
                <div>
                  <h3>
                    {fichaActual
                      ? `${fichaActual.apellidos}, ${fichaActual.nombres}`
                      : "Ficha psicosocial"}
                  </h3>
                  {fichaActual ? (
                    <p className="texto-tenue">
                      {fichaActual.run} · {fichaActual.curso}
                    </p>
                  ) : null}
                </div>
                <label className="campo">
                  <span>Estado de la derivación</span>
                  <select
                    value={fichaActual?.estado ?? ""}
                    disabled={
                      soloLectura ||
                      !fichaActual ||
                      cambiarEstado.isPending ||
                      fichaActual.estado === "CERRADA"
                    }
                    onChange={(evento) =>
                      cambiarEstado.mutate(evento.target.value as EstadoDerivacion)
                    }
                  >
                    {(fichaActual
                      ? SIGUIENTES[fichaActual.estado]
                      : ([] as EstadoDerivacion[])
                    ).map((estado) => (
                      <option key={estado} value={estado}>
                        {etiquetaEstado(estado)}
                      </option>
                    ))}
                  </select>
                </label>
              </div>
              <AlertaError error={detalle.error} />
              <AlertaError error={cambiarEstado.error} />
              {fichaActual ? (
                <>
                  <p>
                    <strong>Motivo:</strong> {fichaActual.motivo}
                  </p>

                  <form onSubmit={alGuardarFicha} className="pagina__pila">
                    <h4>Ficha clínica</h4>
                    <label className="campo">
                      <span>Antecedentes</span>
                      <textarea
                        rows={3}
                        value={antecedentes}
                        disabled={soloLectura}
                        onChange={(evento) => setAntecedentes(evento.target.value)}
                      />
                    </label>
                    <label className="campo">
                      <span>Observaciones</span>
                      <textarea
                        rows={3}
                        value={observaciones}
                        disabled={soloLectura}
                        onChange={(evento) => setObservaciones(evento.target.value)}
                      />
                    </label>
                    <label className="campo">
                      <span>Plan de intervención</span>
                      <textarea
                        rows={3}
                        value={planIntervencion}
                        disabled={soloLectura}
                        onChange={(evento) => setPlanIntervencion(evento.target.value)}
                      />
                    </label>
                    <AlertaError error={guardarFicha.error} />
                    <div className="tabla__acciones">
                      <button
                        type="submit"
                        className="boton boton--primario"
                        disabled={soloLectura || guardarFicha.isPending}
                      >
                        Guardar ficha
                      </button>
                    </div>
                  </form>

                  <h4>Seguimientos</h4>
                  {fichaActual.seguimientos.length === 0 ? (
                    <p className="texto-tenue">Sin seguimientos registrados.</p>
                  ) : (
                    <table className="tabla">
                      <thead>
                        <tr>
                          <th>Fecha</th>
                          <th>Descripción</th>
                        </tr>
                      </thead>
                      <tbody>
                        {fichaActual.seguimientos.map((seguimiento) => (
                          <tr key={seguimiento.id}>
                            <td>{seguimiento.fecha}</td>
                            <td>{seguimiento.descripcion}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  )}
                  <form onSubmit={alAgregarSeguimiento} className="pagina__pila">
                    <div className="rejilla rejilla--dos">
                      <label className="campo">
                        <span>Fecha del seguimiento</span>
                        <input
                          type="date"
                          value={fechaSeguimiento}
                          disabled={soloLectura}
                          onChange={(evento) =>
                            setFechaSeguimiento(evento.target.value)
                          }
                        />
                      </label>
                      <label className="campo">
                        <span>Descripción del seguimiento</span>
                        <textarea
                          rows={2}
                          value={descripcionSeguimiento}
                          disabled={soloLectura}
                          onChange={(evento) =>
                            setDescripcionSeguimiento(evento.target.value)
                          }
                        />
                      </label>
                    </div>
                    <AlertaError error={agregarSeguimiento.error} />
                    <div className="tabla__acciones">
                      <button
                        type="submit"
                        className="boton boton--secundario"
                        disabled={
                          soloLectura ||
                          agregarSeguimiento.isPending ||
                          descripcionSeguimiento.trim() === ""
                        }
                      >
                        Agregar seguimiento
                      </button>
                    </div>
                  </form>
                </>
              ) : detalle.isLoading ? (
                <p className="texto-tenue">Cargando ficha…</p>
              ) : null}
            </section>
          ) : null}
        </>
      )}
    </div>
  );
}
