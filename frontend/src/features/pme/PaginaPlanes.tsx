import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import QRCode from "qrcode";
import { useEffect, useState, type FormEvent } from "react";

import { ErrorApi } from "../../shared/api/cliente";
import { listarRegistros } from "../accesos/api";
import { listarAnios } from "../nucleo/api";
import { useEstablecimiento } from "../nucleo/contextoEstablecimiento";
import {
  crearAcuerdo,
  crearPlan,
  crearReunion,
  eliminarAcuerdo,
  eliminarPlan,
  eliminarReunion,
  generarAccesoReunion,
  listarAcuerdos,
  listarPlanes,
  listarReuniones,
  type ReunionGestion,
} from "./api";

function mensajeDeError(error: unknown): string | null {
  if (!error) {
    return null;
  }
  if (error instanceof ErrorApi) {
    return `${error.message}. ${error.detalle}`;
  }
  return error instanceof Error ? error.message : "Ocurrió un error inesperado.";
}

function Alerta({ error }: { error: unknown }) {
  const mensaje = mensajeDeError(error);
  if (!mensaje) {
    return null;
  }
  return (
    <p className="alerta alerta--error" role="alert">
      {mensaje}
    </p>
  );
}

function CodigoQr({ texto }: { texto: string }) {
  const [imagen, setImagen] = useState<string | null>(null);
  useEffect(() => {
    let activo = true;
    QRCode.toDataURL(texto, { margin: 1, width: 180 })
      .then((url) => {
        if (activo) setImagen(url);
      })
      .catch(() => {
        if (activo) setImagen(null);
      });
    return () => {
      activo = false;
    };
  }, [texto]);
  return imagen ? <img className="qr" src={imagen} alt="Código QR de asistencia" /> : null;
}

export function PaginaPlanes() {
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
    const activo = anios.data.find((anio) => anio.estado === "ACTIVO");
    setAnioId(activo?.id ?? anios.data[0].id);
  }, [anios.data, anioId]);
  const anio = anios.data?.find((item) => item.id === anioId) ?? null;
  const soloLectura = anio?.estado === "CERRADO";

  const planes = useQuery({
    queryKey: ["planes-locales", establecimientoId, anioId],
    queryFn: () => listarPlanes(establecimientoId, anioId),
    enabled: Boolean(seleccionado && anioId),
  });
  const listaPlanes = planes.data ?? [];
  const [planId, setPlanId] = useState("");
  useEffect(() => {
    if (planId && listaPlanes.some((plan) => plan.id === planId)) return;
    setPlanId(listaPlanes[0]?.id ?? "");
  }, [listaPlanes, planId]);

  const reuniones = useQuery({
    queryKey: ["reuniones", establecimientoId, planId],
    queryFn: () => listarReuniones(establecimientoId, planId),
    enabled: Boolean(seleccionado && planId),
  });
  const listaReuniones = reuniones.data ?? [];
  const [reunionId, setReunionId] = useState("");
  useEffect(() => {
    if (reunionId && listaReuniones.some((r) => r.id === reunionId)) return;
    setReunionId(listaReuniones[0]?.id ?? "");
  }, [listaReuniones, reunionId]);
  const reunionSeleccionada =
    listaReuniones.find((reunion) => reunion.id === reunionId) ?? null;

  const acuerdos = useQuery({
    queryKey: ["acuerdos", establecimientoId, reunionId],
    queryFn: () => listarAcuerdos(establecimientoId, reunionId),
    enabled: Boolean(seleccionado && reunionId),
  });

  const registros = useQuery({
    queryKey: ["registros", establecimientoId, reunionSeleccionada?.sesion_publica_id],
    queryFn: () =>
      listarRegistros(establecimientoId, reunionSeleccionada?.sesion_publica_id ?? ""),
    enabled: Boolean(seleccionado && reunionSeleccionada?.sesion_publica_id),
  });

  const [planNombre, setPlanNombre] = useState("");
  const [reunionTitulo, setReunionTitulo] = useState("");
  const [reunionFecha, setReunionFecha] = useState("");
  const [acuerdoTexto, setAcuerdoTexto] = useState("");
  const [acuerdoResponsable, setAcuerdoResponsable] = useState("");
  const [tokens, setTokens] = useState<Record<string, string>>({});

  function refrescar(clave: readonly unknown[]) {
    return consultas.invalidateQueries({ queryKey: clave });
  }

  const nuevoPlan = useMutation({
    mutationFn: () =>
      crearPlan(establecimientoId, {
        anio_escolar_id: anioId,
        nombre: planNombre,
        descripcion: "",
      }),
    onSuccess: async () => {
      setPlanNombre("");
      await refrescar(["planes-locales", establecimientoId, anioId]);
    },
  });

  const borrarPlan = useMutation({
    mutationFn: (id: string) => eliminarPlan(establecimientoId, id),
    onSuccess: () => refrescar(["planes-locales", establecimientoId, anioId]),
  });

  const nuevaReunion = useMutation({
    mutationFn: () =>
      crearReunion(establecimientoId, planId, {
        titulo: reunionTitulo,
        fecha: reunionFecha,
        descripcion: "",
      }),
    onSuccess: async () => {
      setReunionTitulo("");
      setReunionFecha("");
      await refrescar(["reuniones", establecimientoId, planId]);
    },
  });

  const borrarReunion = useMutation({
    mutationFn: (id: string) => eliminarReunion(establecimientoId, id),
    onSuccess: () => refrescar(["reuniones", establecimientoId, planId]),
  });

  const generarAcceso = useMutation({
    mutationFn: (reunion: ReunionGestion) =>
      generarAccesoReunion(establecimientoId, reunion.id),
    onSuccess: async (acceso, reunion) => {
      setTokens((actual) => ({ ...actual, [reunion.id]: acceso.token }));
      await refrescar(["reuniones", establecimientoId, planId]);
      await refrescar(["registros", establecimientoId, acceso.sesion_publica_id]);
    },
  });

  const nuevoAcuerdo = useMutation({
    mutationFn: () =>
      crearAcuerdo(establecimientoId, reunionId, {
        texto: acuerdoTexto,
        responsable: acuerdoResponsable || undefined,
      }),
    onSuccess: async () => {
      setAcuerdoTexto("");
      setAcuerdoResponsable("");
      await refrescar(["acuerdos", establecimientoId, reunionId]);
    },
  });

  const borrarAcuerdo = useMutation({
    mutationFn: (id: string) => eliminarAcuerdo(establecimientoId, reunionId, id),
    onSuccess: () => refrescar(["acuerdos", establecimientoId, reunionId]),
  });

  function alCrearPlan(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault();
    nuevoPlan.mutate();
  }
  function alCrearReunion(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault();
    nuevaReunion.mutate();
  }
  function alCrearAcuerdo(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault();
    nuevoAcuerdo.mutate();
  }

  const tokenReunion = reunionSeleccionada
    ? tokens[reunionSeleccionada.id]
    : undefined;
  const enlace = tokenReunion
    ? `${window.location.origin}/p/${tokenReunion}`
    : "";

  return (
    <div className="pagina__pila">
      <header className="pagina__cabecera">
        <div>
          <h2>Planes locales y reuniones</h2>
          <p>
            Planes por año, reuniones con acuerdos y asistencia por QR reutilizando
            los accesos públicos y la evidencia de firma.
          </p>
        </div>
      </header>

      {!seleccionado ? (
        <p className="texto-tenue">Selecciona un establecimiento en la cabecera.</p>
      ) : (
        <>
          <section className="tarjeta">
            <label className="campo">
              <span>Año escolar</span>
              <select
                value={anioId}
                onChange={(evento) => {
                  setAnioId(evento.target.value);
                  setPlanId("");
                  setReunionId("");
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
            {soloLectura ? (
              <p className="alerta alerta--info">
                Año cerrado: planes, reuniones y acuerdos en solo lectura.
              </p>
            ) : (
              <form className="formulario" onSubmit={alCrearPlan}>
                <label className="campo">
                  <span>Nuevo plan local</span>
                  <input
                    value={planNombre}
                    onChange={(evento) => setPlanNombre(evento.target.value)}
                    placeholder="Plan local de convivencia"
                    required
                    minLength={2}
                  />
                </label>
                <Alerta error={nuevoPlan.error} />
                <button
                  type="submit"
                  className="boton boton--primario"
                  disabled={nuevoPlan.isPending}
                >
                  Crear plan
                </button>
              </form>
            )}
          </section>

          <div className="rejilla rejilla--dos">
            <section className="tarjeta">
              <h3>Planes locales</h3>
              <Alerta error={planes.error} />
              <Alerta error={borrarPlan.error} />
              {listaPlanes.length === 0 ? (
                <p className="texto-tenue">Todavía no hay planes en este año.</p>
              ) : (
                <table className="tabla">
                  <tbody>
                    {listaPlanes.map((plan) => (
                      <tr key={plan.id}>
                        <td>
                          <button
                            type="button"
                            className={`boton boton--mini ${
                              plan.id === planId ? "boton--primario" : "boton--secundario"
                            }`}
                            onClick={() => {
                              setPlanId(plan.id);
                              setReunionId("");
                            }}
                          >
                            {plan.nombre}
                          </button>
                        </td>
                        <td className="tabla__acciones">
                          {!soloLectura ? (
                            <button
                              type="button"
                              className="boton boton--mini"
                              disabled={borrarPlan.isPending}
                              onClick={() => borrarPlan.mutate(plan.id)}
                            >
                              Eliminar
                            </button>
                          ) : null}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              )}

              {planId ? (
                <>
                  <h3>Reuniones del plan</h3>
                  {!soloLectura ? (
                    <form className="formulario" onSubmit={alCrearReunion}>
                      <label className="campo">
                        <span>Título</span>
                        <input
                          value={reunionTitulo}
                          onChange={(evento) => setReunionTitulo(evento.target.value)}
                          placeholder="Reunión mensual de gestión"
                          required
                          minLength={2}
                        />
                      </label>
                      <label className="campo">
                        <span>Fecha</span>
                        <input
                          type="date"
                          value={reunionFecha}
                          onChange={(evento) => setReunionFecha(evento.target.value)}
                          required
                        />
                      </label>
                      <Alerta error={nuevaReunion.error} />
                      <button
                        type="submit"
                        className="boton boton--primario"
                        disabled={nuevaReunion.isPending}
                      >
                        Crear reunión
                      </button>
                    </form>
                  ) : null}
                  <Alerta error={reuniones.error} />
                  <Alerta error={borrarReunion.error} />
                  <Alerta error={generarAcceso.error} />
                  {listaReuniones.length === 0 ? (
                    <p className="texto-tenue">Sin reuniones todavía.</p>
                  ) : (
                    <table className="tabla">
                      <thead>
                        <tr>
                          <th>Reunión</th>
                          <th>Fecha</th>
                          <th />
                        </tr>
                      </thead>
                      <tbody>
                        {listaReuniones.map((reunion) => (
                          <tr key={reunion.id}>
                            <td>
                              <button
                                type="button"
                                className={`boton boton--mini ${
                                  reunion.id === reunionId
                                    ? "boton--primario"
                                    : "boton--secundario"
                                }`}
                                onClick={() => setReunionId(reunion.id)}
                              >
                                {reunion.titulo}
                              </button>
                            </td>
                            <td>{reunion.fecha}</td>
                            <td className="tabla__acciones">
                              {!soloLectura && !reunion.sesion_publica_id ? (
                                <button
                                  type="button"
                                  className="boton boton--mini boton--primario"
                                  disabled={generarAcceso.isPending}
                                  onClick={() => generarAcceso.mutate(reunion)}
                                >
                                  Generar enlace de asistencia
                                </button>
                              ) : null}
                              {!soloLectura ? (
                                <button
                                  type="button"
                                  className="boton boton--mini"
                                  disabled={borrarReunion.isPending}
                                  onClick={() => borrarReunion.mutate(reunion.id)}
                                >
                                  Eliminar
                                </button>
                              ) : null}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  )}
                </>
              ) : null}
            </section>

            <section className="tarjeta">
              <h3>Reunión seleccionada</h3>
              {!reunionSeleccionada ? (
                <p className="texto-tenue">
                  Selecciona o crea una reunión para ver acuerdos y asistencia.
                </p>
              ) : (
                <>
                  {enlace ? (
                    <div className="enlace">
                      <p className="texto-tenue">
                        Enlace de asistencia (se muestra una sola vez):
                      </p>
                      <CodigoQr texto={enlace} />
                      <code className="enlace__texto">{enlace}</code>
                    </div>
                  ) : reunionSeleccionada.sesion_publica_id ? (
                    <p className="alerta alerta--info">
                      Esta reunión ya tiene un enlace de asistencia. El token solo se
                      mostró al generarlo.
                    </p>
                  ) : null}

                  <h4>Acuerdos</h4>
                  {!soloLectura ? (
                    <form className="formulario" onSubmit={alCrearAcuerdo}>
                      <label className="campo">
                        <span>Acuerdo</span>
                        <input
                          value={acuerdoTexto}
                          onChange={(evento) => setAcuerdoTexto(evento.target.value)}
                          placeholder="Realizar jornada de convivencia en mayo"
                          required
                          minLength={2}
                        />
                      </label>
                      <label className="campo">
                        <span>Responsable (opcional)</span>
                        <input
                          value={acuerdoResponsable}
                          onChange={(evento) =>
                            setAcuerdoResponsable(evento.target.value)
                          }
                        />
                      </label>
                      <Alerta error={nuevoAcuerdo.error} />
                      <button
                        type="submit"
                        className="boton boton--primario"
                        disabled={nuevoAcuerdo.isPending}
                      >
                        Registrar acuerdo
                      </button>
                    </form>
                  ) : null}
                  <Alerta error={acuerdos.error} />
                  <Alerta error={borrarAcuerdo.error} />
                  {acuerdos.data && acuerdos.data.length === 0 ? (
                    <p className="texto-tenue">Sin acuerdos registrados.</p>
                  ) : null}
                  {acuerdos.data && acuerdos.data.length > 0 ? (
                    <table className="tabla">
                      <tbody>
                        {acuerdos.data.map((acuerdo) => (
                          <tr key={acuerdo.id}>
                            <td>
                              {acuerdo.texto}
                              {acuerdo.responsable ? (
                                <span className="texto-tenue">
                                  {" "}
                                  · {acuerdo.responsable}
                                </span>
                              ) : null}
                            </td>
                            <td className="tabla__acciones">
                              {!soloLectura ? (
                                <button
                                  type="button"
                                  className="boton boton--mini"
                                  disabled={borrarAcuerdo.isPending}
                                  onClick={() => borrarAcuerdo.mutate(acuerdo.id)}
                                >
                                  Eliminar
                                </button>
                              ) : null}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  ) : null}

                  {reunionSeleccionada.sesion_publica_id ? (
                    <>
                      <h4>Asistencia firmada</h4>
                      <Alerta error={registros.error} />
                      {registros.data && registros.data.length === 0 ? (
                        <p className="texto-tenue">Todavía no firma nadie.</p>
                      ) : null}
                      {registros.data && registros.data.length > 0 ? (
                        <table className="tabla">
                          <thead>
                            <tr>
                              <th>RUN</th>
                              <th>Nombre</th>
                              <th>Hora</th>
                            </tr>
                          </thead>
                          <tbody>
                            {registros.data.map((registro) => (
                              <tr key={registro.id}>
                                <td>{registro.run}</td>
                                <td>{registro.nombre}</td>
                                <td>
                                  {new Date(registro.creado_en).toLocaleTimeString("es-CL")}
                                </td>
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      ) : null}
                    </>
                  ) : null}
                </>
              )}
            </section>
          </div>
        </>
      )}
    </div>
  );
}
