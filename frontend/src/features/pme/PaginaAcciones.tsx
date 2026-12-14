import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useEffect, useState, type FormEvent } from "react";

import { ErrorApi } from "../../shared/api/cliente";
import { listarAnios } from "../nucleo/api";
import { useEstablecimiento } from "../nucleo/contextoEstablecimiento";
import {
  actualizarAccion,
  crearAccion,
  eliminarAccion,
  listarAcciones,
  obtenerSeleccion,
  type AccionPme,
} from "./api";

const FORM_VACIO = {
  codigo_estandar: "",
  nombre: "",
  descripcion: "",
  meta: "",
  responsable: "",
  fecha_inicio: "",
  fecha_fin: "",
  presupuesto_clp: 0,
  requiere_evidencia: false,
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

const CLP = new Intl.NumberFormat("es-CL", {
  style: "currency",
  currency: "CLP",
  maximumFractionDigits: 0,
});

function plazo(accion: AccionPme): string {
  if (!accion.fecha_inicio && !accion.fecha_fin) {
    return "—";
  }
  return `${accion.fecha_inicio ?? "—"} → ${accion.fecha_fin ?? "—"}`;
}

export function PaginaAcciones() {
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
    if (anioId || !anios.data?.length) {
      return;
    }
    const activo = anios.data.find((anio) => anio.estado === "ACTIVO");
    setAnioId(activo?.id ?? anios.data[0].id);
  }, [anios.data, anioId]);
  const anio = anios.data?.find((item) => item.id === anioId) ?? null;
  const soloLectura = anio?.estado === "CERRADO";

  const seleccion = useQuery({
    queryKey: ["seleccion-pme", establecimientoId, anioId],
    queryFn: () => obtenerSeleccion(establecimientoId, anioId),
    enabled: Boolean(seleccionado && anioId),
  });
  const estandares = seleccion.data?.estandares ?? [];

  const acciones = useQuery({
    queryKey: ["acciones-pme", establecimientoId, anioId],
    queryFn: () => listarAcciones(establecimientoId, anioId),
    enabled: Boolean(seleccionado && anioId),
  });

  const [form, setForm] = useState(FORM_VACIO);
  const [editandoId, setEditandoId] = useState<string | null>(null);

  useEffect(() => {
    if (form.codigo_estandar || estandares.length === 0) {
      return;
    }
    setForm((actual) => ({
      ...actual,
      codigo_estandar: estandares[0].codigo,
    }));
  }, [estandares, form.codigo_estandar]);

  function limpiarFormulario() {
    setForm({
      ...FORM_VACIO,
      codigo_estandar: estandares[0]?.codigo ?? "",
    });
    setEditandoId(null);
  }

  function refrescar() {
    return consultas.invalidateQueries({
      queryKey: ["acciones-pme", establecimientoId, anioId],
    });
  }

  const guardar = useMutation({
    mutationFn: () => {
      const datos = {
        codigo_estandar: form.codigo_estandar,
        nombre: form.nombre,
        descripcion: form.descripcion,
        meta: form.meta,
        responsable: form.responsable,
        fecha_inicio: form.fecha_inicio || null,
        fecha_fin: form.fecha_fin || null,
        presupuesto_clp: Number(form.presupuesto_clp) || 0,
        requiere_evidencia: form.requiere_evidencia,
      };
      return editandoId
        ? actualizarAccion(establecimientoId, editandoId, datos)
        : crearAccion(establecimientoId, {
            anio_escolar_id: anioId,
            ...datos,
          });
    },
    onSuccess: async () => {
      limpiarFormulario();
      await refrescar();
    },
  });

  const eliminar = useMutation({
    mutationFn: (accion: AccionPme) =>
      eliminarAccion(establecimientoId, accion.id),
    onSuccess: refrescar,
  });

  function alGuardar(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault();
    guardar.mutate();
  }

  function alEditar(accion: AccionPme) {
    setEditandoId(accion.id);
    setForm({
      codigo_estandar: accion.codigo_estandar,
      nombre: accion.nombre,
      descripcion: accion.descripcion,
      meta: accion.meta,
      responsable: accion.responsable,
      fecha_inicio: accion.fecha_inicio ?? "",
      fecha_fin: accion.fecha_fin ?? "",
      presupuesto_clp: accion.presupuesto_clp,
      requiere_evidencia: accion.requiere_evidencia,
    });
  }

  function alEliminar(accion: AccionPme) {
    if (window.confirm(`¿Eliminar la acción «${accion.nombre}»?`)) {
      eliminar.mutate(accion);
    }
  }

  return (
    <div className="pagina__pila">
      <header className="pagina__cabecera">
        <div>
          <h2>Acciones PME</h2>
          <p>
            Acciones del año vinculadas a un estándar seleccionado, con meta,
            responsable, plazos, presupuesto en CLP y requisito de evidencia.
          </p>
        </div>
      </header>

      {!seleccionado ? (
        <p className="texto-tenue">Selecciona un establecimiento en la cabecera.</p>
      ) : (
        <div className="rejilla rejilla--dos">
          <section className="tarjeta">
            <h3>{editandoId ? "Editar acción" : "Nueva acción"}</h3>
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
                Este año está cerrado: las acciones no se pueden modificar.
              </p>
            ) : estandares.length === 0 ? (
              <p className="alerta alerta--info">
                Primero selecciona al menos un estándar en la pantalla de PME.
              </p>
            ) : (
              <form className="formulario" onSubmit={alGuardar}>
                <label className="campo">
                  <span>Estándar</span>
                  <select
                    value={form.codigo_estandar}
                    onChange={(evento) =>
                      setForm({ ...form, codigo_estandar: evento.target.value })
                    }
                  >
                    {estandares.map((estandar) => (
                      <option key={estandar.codigo} value={estandar.codigo}>
                        {estandar.codigo} · {estandar.enunciado}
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
                  <span>Meta</span>
                  <textarea
                    value={form.meta}
                    onChange={(evento) =>
                      setForm({ ...form, meta: evento.target.value })
                    }
                    rows={2}
                    required
                    minLength={2}
                  />
                </label>
                <label className="campo">
                  <span>Responsable</span>
                  <input
                    value={form.responsable}
                    onChange={(evento) =>
                      setForm({ ...form, responsable: evento.target.value })
                    }
                    required
                    minLength={2}
                    maxLength={120}
                  />
                </label>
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
                  <span>Presupuesto (CLP)</span>
                  <input
                    type="number"
                    min={0}
                    step={1}
                    value={form.presupuesto_clp}
                    onChange={(evento) =>
                      setForm({
                        ...form,
                        presupuesto_clp: Number(evento.target.value),
                      })
                    }
                  />
                </label>
                <label className="campo">
                  <span>
                    <input
                      type="checkbox"
                      checked={form.requiere_evidencia}
                      onChange={(evento) =>
                        setForm({
                          ...form,
                          requiere_evidencia: evento.target.checked,
                        })
                      }
                    />{" "}
                    Requiere evidencia
                  </span>
                </label>
                <Alerta error={guardar.error} />
                <div className="tabla__acciones">
                  <button
                    type="submit"
                    className="boton boton--primario"
                    disabled={guardar.isPending}
                  >
                    {editandoId ? "Guardar cambios" : "Crear acción"}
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
            <h3>Acciones del año</h3>
            <Alerta error={acciones.error} />
            <Alerta error={eliminar.error} />
            {acciones.isPending ? <p className="texto-tenue">Cargando…</p> : null}
            {acciones.data && acciones.data.length === 0 ? (
              <p className="texto-tenue">Todavía no hay acciones en este año.</p>
            ) : null}
            {acciones.data && acciones.data.length > 0 ? (
              <table className="tabla">
                <thead>
                  <tr>
                    <th>Estándar</th>
                    <th>Acción</th>
                    <th>Responsable</th>
                    <th>Plazo</th>
                    <th>Presupuesto</th>
                    <th />
                  </tr>
                </thead>
                <tbody>
                  {acciones.data.map((accion) => (
                    <tr key={accion.id}>
                      <td>{accion.codigo_estandar}</td>
                      <td>
                        <strong>{accion.nombre}</strong>
                        <br />
                        <span className="texto-tenue">{accion.meta}</span>
                        {accion.requiere_evidencia ? (
                          <>
                            {" "}
                            <span className="insignia insignia--activo">Evidencia</span>
                          </>
                        ) : null}
                      </td>
                      <td>{accion.responsable}</td>
                      <td>{plazo(accion)}</td>
                      <td>{CLP.format(accion.presupuesto_clp)}</td>
                      <td className="tabla__acciones">
                        {!soloLectura ? (
                          <>
                            <button
                              type="button"
                              className="boton boton--mini boton--secundario"
                              onClick={() => alEditar(accion)}
                            >
                              Editar
                            </button>
                            <button
                              type="button"
                              className="boton boton--mini"
                              disabled={eliminar.isPending}
                              onClick={() => alEliminar(accion)}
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
          </section>
        </div>
      )}
    </div>
  );
}
