import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import QRCode from "qrcode";
import { useEffect, useState, type FormEvent } from "react";

import { ErrorApi } from "../../shared/api/cliente";
import { listarAnios } from "../nucleo/api";
import { useEstablecimiento } from "../nucleo/contextoEstablecimiento";
import { listarAcciones } from "../pme/api";
import {
  actualizarTaller,
  crearTaller,
  eliminarTaller,
  generarAccesoTaller,
  listarTalleres,
  type Taller,
  type TipoTaller,
} from "./api";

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
  return imagen ? (
    <img className="qr" src={imagen} alt="Código QR de asistencia" />
  ) : null;
}

const FORM_VACIO = {
  accion_pme_id: "",
  tipo: "TALLER" as TipoTaller,
  nombre: "",
  descripcion: "",
  fecha_inicio: "",
  fecha_fin: "",
  lugar: "",
  responsable: "",
};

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

export function PaginaTalleres() {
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

  const acciones = useQuery({
    queryKey: ["acciones-pme", establecimientoId, anioId],
    queryFn: () => listarAcciones(establecimientoId, anioId),
    enabled: Boolean(seleccionado && anioId),
  });
  const listaAcciones = acciones.data ?? [];

  const talleres = useQuery({
    queryKey: ["talleres", establecimientoId, anioId],
    queryFn: () => listarTalleres(establecimientoId, anioId),
    enabled: Boolean(seleccionado && anioId),
  });

  const [form, setForm] = useState(FORM_VACIO);
  const [editandoId, setEditandoId] = useState<string | null>(null);
  const [accesos, setAccesos] = useState<Record<string, string>>({});

  useEffect(() => {
    if (form.accion_pme_id || listaAcciones.length === 0) return;
    setForm((actual) => ({ ...actual, accion_pme_id: listaAcciones[0].id }));
  }, [form.accion_pme_id, listaAcciones]);

  function limpiarFormulario() {
    setForm({ ...FORM_VACIO, accion_pme_id: listaAcciones[0]?.id ?? "" });
    setEditandoId(null);
  }

  function refrescar() {
    return consultas.invalidateQueries({
      queryKey: ["talleres", establecimientoId, anioId],
    });
  }

  const guardar = useMutation({
    mutationFn: () => {
      const datos = {
        accion_pme_id: form.accion_pme_id,
        tipo: form.tipo,
        nombre: form.nombre,
        descripcion: form.descripcion,
        fecha_inicio: form.fecha_inicio || null,
        fecha_fin: form.fecha_fin || null,
        lugar: form.lugar,
        responsable: form.responsable,
      };
      return editandoId
        ? actualizarTaller(establecimientoId, editandoId, datos)
        : crearTaller(establecimientoId, { anio_escolar_id: anioId, ...datos });
    },
    onSuccess: async () => {
      limpiarFormulario();
      await refrescar();
    },
  });

  const eliminar = useMutation({
    mutationFn: (taller: Taller) => eliminarTaller(establecimientoId, taller.id),
    onSuccess: refrescar,
  });

  const generarAcceso = useMutation({
    mutationFn: (taller: Taller) => generarAccesoTaller(establecimientoId, taller.id),
    onSuccess: async (acceso, taller) => {
      setAccesos((actual) => ({ ...actual, [taller.id]: acceso.token }));
      await refrescar();
    },
  });

  function alGuardar(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault();
    guardar.mutate();
  }

  function alEditar(taller: Taller) {
    setEditandoId(taller.id);
    setForm({
      accion_pme_id: taller.accion_pme_id,
      tipo: taller.tipo,
      nombre: taller.nombre,
      descripcion: taller.descripcion,
      fecha_inicio: taller.fecha_inicio ?? "",
      fecha_fin: taller.fecha_fin ?? "",
      lugar: taller.lugar,
      responsable: taller.responsable,
    });
  }

  function alEliminar(taller: Taller) {
    if (window.confirm(`¿Eliminar «${taller.nombre}»?`)) {
      eliminar.mutate(taller);
    }
  }

  return (
    <div className="pagina__pila">
      <header className="pagina__cabecera">
        <div>
          <h2>Talleres y salidas</h2>
          <p>
            Talleres y salidas pedagógicas del año, vinculados a una acción PME.
          </p>
        </div>
      </header>

      {!seleccionado ? (
        <p className="texto-tenue">Selecciona un establecimiento en la cabecera.</p>
      ) : (
        <div className="rejilla rejilla--dos">
          <section className="tarjeta">
            <h3>{editandoId ? "Editar taller o salida" : "Nuevo taller o salida"}</h3>
            <label className="campo">
              <span>Año escolar</span>
              <select
                value={anioId}
                onChange={(evento) => {
                  setAnioId(evento.target.value);
                  setEditandoId(null);
                  setForm(FORM_VACIO);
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
                Este año está cerrado: los talleres no se pueden modificar.
              </p>
            ) : listaAcciones.length === 0 ? (
              <p className="alerta alerta--info">
                Primero crea una acción PME en este año para poder vincular el taller.
              </p>
            ) : (
              <form className="formulario" onSubmit={alGuardar}>
                <label className="campo">
                  <span>Tipo</span>
                  <select
                    value={form.tipo}
                    onChange={(evento) =>
                      setForm({ ...form, tipo: evento.target.value as TipoTaller })
                    }
                  >
                    <option value="TALLER">Taller</option>
                    <option value="SALIDA">Salida pedagógica</option>
                  </select>
                </label>
                <label className="campo">
                  <span>Acción PME</span>
                  <select
                    value={form.accion_pme_id}
                    onChange={(evento) =>
                      setForm({ ...form, accion_pme_id: evento.target.value })
                    }
                  >
                    {listaAcciones.map((accion) => (
                      <option key={accion.id} value={accion.id}>
                        {accion.codigo_estandar} · {accion.nombre}
                      </option>
                    ))}
                  </select>
                </label>
                <label className="campo">
                  <span>Nombre</span>
                  <input
                    value={form.nombre}
                    onChange={(evento) =>
                      setForm({ ...form, nombre: evento.target.value })
                    }
                    required
                    minLength={2}
                    maxLength={200}
                  />
                </label>
                <label className="campo">
                  <span>Lugar (opcional)</span>
                  <input
                    value={form.lugar}
                    onChange={(evento) =>
                      setForm({ ...form, lugar: evento.target.value })
                    }
                  />
                </label>
                <label className="campo">
                  <span>Responsable (opcional)</span>
                  <input
                    value={form.responsable}
                    onChange={(evento) =>
                      setForm({ ...form, responsable: evento.target.value })
                    }
                  />
                </label>
                <div className="rejilla rejilla--dos">
                  <label className="campo">
                    <span>Inicio</span>
                    <input
                      type="date"
                      value={form.fecha_inicio}
                      onChange={(evento) =>
                        setForm({ ...form, fecha_inicio: evento.target.value })
                      }
                    />
                  </label>
                  <label className="campo">
                    <span>Término</span>
                    <input
                      type="date"
                      value={form.fecha_fin}
                      onChange={(evento) =>
                        setForm({ ...form, fecha_fin: evento.target.value })
                      }
                    />
                  </label>
                </div>
                <label className="campo">
                  <span>Descripción (opcional)</span>
                  <textarea
                    value={form.descripcion}
                    onChange={(evento) =>
                      setForm({ ...form, descripcion: evento.target.value })
                    }
                    rows={2}
                  />
                </label>
                <Alerta error={guardar.error} />
                <div className="tabla__acciones">
                  <button
                    type="submit"
                    className="boton boton--primario"
                    disabled={guardar.isPending}
                  >
                    {editandoId ? "Guardar cambios" : "Crear taller o salida"}
                  </button>
                  {editandoId ? (
                    <button
                      type="button"
                      className="boton boton--fantasma"
                      onClick={limpiarFormulario}
                    >
                      Cancelar
                    </button>
                  ) : null}
                </div>
              </form>
            )}
          </section>

          <section className="tarjeta">
            <h3>Talleres y salidas del año</h3>
            <Alerta error={talleres.error} />
            <Alerta error={eliminar.error} />
            <Alerta error={generarAcceso.error} />
            {talleres.isPending ? <p className="texto-tenue">Cargando…</p> : null}
            {talleres.data && talleres.data.length === 0 ? (
              <p className="texto-tenue">Todavía no hay talleres en este año.</p>
            ) : null}
            {talleres.data && talleres.data.length > 0 ? (
              <table className="tabla">
                <thead>
                  <tr>
                    <th>Tipo</th>
                    <th>Nombre</th>
                    <th>Acción</th>
                    <th>Fechas</th>
                    <th />
                  </tr>
                </thead>
                <tbody>
                  {talleres.data.map((taller) => (
                    <tr key={taller.id}>
                      <td>
                        <span className="insignia insignia--activo">
                          {taller.tipo === "SALIDA" ? "Salida" : "Taller"}
                        </span>
                      </td>
                      <td>
                        <strong>{taller.nombre}</strong>
                        {taller.lugar ? (
                          <span className="texto-tenue"> · {taller.lugar}</span>
                        ) : null}
                      </td>
                      <td>{taller.codigo_estandar}</td>
                      <td>
                        {taller.fecha_inicio || taller.fecha_fin
                          ? `${taller.fecha_inicio ?? "—"} → ${taller.fecha_fin ?? "—"}`
                          : "—"}
                      </td>
                      <td className="tabla__acciones">
                        {!soloLectura ? (
                          <>
                            {!taller.sesion_publica_id ? (
                              <button
                                type="button"
                                className="boton boton--mini boton--primario"
                                disabled={generarAcceso.isPending}
                                onClick={() => generarAcceso.mutate(taller)}
                              >
                                Generar enlace de asistencia
                              </button>
                            ) : null}
                            <button
                              type="button"
                              className="boton boton--mini boton--secundario"
                              onClick={() => alEditar(taller)}
                            >
                              Editar
                            </button>
                            <button
                              type="button"
                              className="boton boton--mini"
                              disabled={eliminar.isPending}
                              onClick={() => alEliminar(taller)}
                            >
                              Eliminar
                            </button>
                          </>
                        ) : (
                          <span className="texto-tenue">Solo lectura</span>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            ) : null}
            {Object.entries(accesos).map(([id, token]) => {
              const enlace = `${window.location.origin}/p/${token}`;
              return (
                <div className="enlace" key={id}>
                  <p className="texto-tenue">
                    Enlace de asistencia (se muestra una sola vez):
                  </p>
                  <CodigoQr texto={enlace} />
                  <code className="enlace__texto">{enlace}</code>
                </div>
              );
            })}
          </section>
        </div>
      )}
    </div>
  );
}
