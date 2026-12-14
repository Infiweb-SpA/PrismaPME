import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useEffect, useState, type FormEvent } from "react";

import { ErrorApi } from "../../shared/api/cliente";
import { listarAnios } from "../nucleo/api";
import { useEstablecimiento } from "../nucleo/contextoEstablecimiento";
import {
  actualizarApoderado,
  crearApoderado,
  desvincularApoderado,
  eliminarApoderado,
  listarApoderados,
  listarApoderadosDeEstudiante,
  listarEstudiantes,
  vincularApoderado,
  type Apoderado,
} from "./api";

const FORM_VACIO = { run: "", nombres: "", apellidos: "", correo: "", telefono: "" };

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

export function PaginaApoderados() {
  const consultas = useQueryClient();
  const { seleccionado } = useEstablecimiento();
  const establecimientoId = seleccionado?.id ?? "";

  const apoderados = useQuery({
    queryKey: ["apoderados", establecimientoId],
    queryFn: () => listarApoderados(establecimientoId),
    enabled: Boolean(seleccionado),
  });
  const listaApoderados = apoderados.data ?? [];

  const [form, setForm] = useState(FORM_VACIO);
  const [editandoId, setEditandoId] = useState<string | null>(null);

  function limpiarFormulario() {
    setForm(FORM_VACIO);
    setEditandoId(null);
  }

  function refrescarApoderados() {
    return consultas.invalidateQueries({ queryKey: ["apoderados", establecimientoId] });
  }

  const guardar = useMutation({
    mutationFn: () => {
      const datos = {
        run: form.run,
        nombres: form.nombres,
        apellidos: form.apellidos,
        correo: form.correo || undefined,
        telefono: form.telefono || undefined,
      };
      return editandoId
        ? actualizarApoderado(establecimientoId, editandoId, datos)
        : crearApoderado(establecimientoId, datos);
    },
    onSuccess: async () => {
      limpiarFormulario();
      await refrescarApoderados();
    },
  });

  const eliminar = useMutation({
    mutationFn: (apoderado: Apoderado) =>
      eliminarApoderado(establecimientoId, apoderado.id),
    onSuccess: refrescarApoderados,
  });

  function alGuardar(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault();
    guardar.mutate();
  }

  function alEditar(apoderado: Apoderado) {
    setEditandoId(apoderado.id);
    setForm({
      run: apoderado.run,
      nombres: apoderado.nombres,
      apellidos: apoderado.apellidos,
      correo: apoderado.correo ?? "",
      telefono: apoderado.telefono ?? "",
    });
  }

  function alEliminar(apoderado: Apoderado) {
    if (window.confirm(`¿Eliminar a ${apoderado.nombres} ${apoderado.apellidos}?`)) {
      eliminar.mutate(apoderado);
    }
  }

  // --- vínculos con estudiantes ---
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

  const estudiantes = useQuery({
    queryKey: ["estudiantes", establecimientoId, anioId],
    queryFn: () => listarEstudiantes(establecimientoId, anioId),
    enabled: Boolean(seleccionado && anioId),
  });
  const listaEstudiantes = estudiantes.data ?? [];

  const [estudianteId, setEstudianteId] = useState("");
  useEffect(() => {
    if (estudianteId && listaEstudiantes.some((item) => item.id === estudianteId)) {
      return;
    }
    setEstudianteId(listaEstudiantes[0]?.id ?? "");
  }, [listaEstudiantes, estudianteId]);

  const vinculos = useQuery({
    queryKey: ["vinculos", establecimientoId, estudianteId],
    queryFn: () => listarApoderadosDeEstudiante(establecimientoId, estudianteId),
    enabled: Boolean(seleccionado && estudianteId),
  });
  const listaVinculos = vinculos.data ?? [];

  const [apoderadoId, setApoderadoId] = useState("");
  const [parentesco, setParentesco] = useState("");
  const [titular, setTitular] = useState(false);

  useEffect(() => {
    if (!apoderadoId && listaApoderados.length > 0) {
      setApoderadoId(listaApoderados[0].id);
    }
  }, [apoderadoId, listaApoderados]);

  function refrescarVinculos() {
    return consultas.invalidateQueries({
      queryKey: ["vinculos", establecimientoId, estudianteId],
    });
  }

  const vincular = useMutation({
    mutationFn: () =>
      vincularApoderado(establecimientoId, estudianteId, {
        apoderado_id: apoderadoId,
        parentesco,
        es_titular: titular,
      }),
    onSuccess: async () => {
      setParentesco("");
      setTitular(false);
      await refrescarVinculos();
    },
  });

  const desvincular = useMutation({
    mutationFn: (apoderadoVinculadoId: string) =>
      desvincularApoderado(establecimientoId, estudianteId, apoderadoVinculadoId),
    onSuccess: refrescarVinculos,
  });

  function alVincular(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault();
    vincular.mutate();
  }

  return (
    <div className="pagina__pila">
      <header className="pagina__cabecera">
        <div>
          <h2>Apoderados</h2>
          <p>
            Apoderados del establecimiento y sus vínculos con estudiantes, con
            parentesco y titular único por estudiante.
          </p>
        </div>
      </header>

      {!seleccionado ? (
        <p className="texto-tenue">Selecciona un establecimiento en la cabecera.</p>
      ) : (
        <div className="rejilla rejilla--dos">
          <section className="tarjeta">
            <h3>{editandoId ? "Editar apoderado" : "Nuevo apoderado"}</h3>
            <form className="formulario" onSubmit={alGuardar}>
              <label className="campo">
                <span>RUN</span>
                <input
                  value={form.run}
                  onChange={(evento) => setForm({ ...form, run: evento.target.value })}
                  placeholder="12.345.678-5"
                  required
                />
              </label>
              <label className="campo">
                <span>Nombres</span>
                <input
                  value={form.nombres}
                  onChange={(evento) =>
                    setForm({ ...form, nombres: evento.target.value })
                  }
                  required
                  minLength={2}
                />
              </label>
              <label className="campo">
                <span>Apellidos</span>
                <input
                  value={form.apellidos}
                  onChange={(evento) =>
                    setForm({ ...form, apellidos: evento.target.value })
                  }
                  required
                  minLength={2}
                />
              </label>
              <label className="campo">
                <span>Correo (opcional)</span>
                <input
                  type="email"
                  value={form.correo}
                  onChange={(evento) =>
                    setForm({ ...form, correo: evento.target.value })
                  }
                />
              </label>
              <label className="campo">
                <span>Teléfono (opcional)</span>
                <input
                  value={form.telefono}
                  onChange={(evento) =>
                    setForm({ ...form, telefono: evento.target.value })
                  }
                />
              </label>
              <Alerta error={guardar.error} />
              <div className="tabla__acciones">
                <button
                  type="submit"
                  className="boton boton--primario"
                  disabled={guardar.isPending}
                >
                  {editandoId ? "Guardar cambios" : "Agregar apoderado"}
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

            <h3>Apoderados</h3>
            <Alerta error={apoderados.error} />
            <Alerta error={eliminar.error} />
            {apoderados.data && apoderados.data.length === 0 ? (
              <p className="texto-tenue">Todavía no hay apoderados.</p>
            ) : null}
            {listaApoderados.length > 0 ? (
              <table className="tabla">
                <thead>
                  <tr>
                    <th>RUN</th>
                    <th>Nombre</th>
                    <th />
                  </tr>
                </thead>
                <tbody>
                  {listaApoderados.map((apoderado) => (
                    <tr key={apoderado.id}>
                      <td>{apoderado.run}</td>
                      <td>
                        {apoderado.apellidos}, {apoderado.nombres}
                      </td>
                      <td className="tabla__acciones">
                        <button
                          type="button"
                          className="boton boton--mini boton--secundario"
                          onClick={() => alEditar(apoderado)}
                        >
                          Editar
                        </button>
                        <button
                          type="button"
                          className="boton boton--mini"
                          disabled={eliminar.isPending}
                          onClick={() => alEliminar(apoderado)}
                        >
                          Eliminar
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            ) : null}
          </section>

          <section className="tarjeta">
            <h3>Vínculos con estudiantes</h3>
            <label className="campo">
              <span>Año escolar</span>
              <select
                value={anioId}
                onChange={(evento) => setAnioId(evento.target.value)}
              >
                {(anios.data ?? []).map((item) => (
                  <option key={item.id} value={item.id}>
                    {item.nombre}
                  </option>
                ))}
              </select>
            </label>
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

            {listaEstudiantes.length === 0 ? (
              <p className="texto-tenue">
                No hay estudiantes en este año. Créalos en la pantalla de Estudiantes.
              </p>
            ) : (
              <>
                <Alerta error={vinculos.error} />
                <Alerta error={desvincular.error} />
                {listaVinculos.length === 0 ? (
                  <p className="texto-tenue">Este estudiante no tiene apoderados.</p>
                ) : (
                  <table className="tabla">
                    <thead>
                      <tr>
                        <th>Apoderado</th>
                        <th>Parentesco</th>
                        <th />
                      </tr>
                    </thead>
                    <tbody>
                      {listaVinculos.map((vinculo) => (
                        <tr key={vinculo.apoderado_id}>
                          <td>
                            {vinculo.apellidos}, {vinculo.nombres} ({vinculo.run})
                            {vinculo.es_titular ? (
                              <span className="insignia insignia--activo">Titular</span>
                            ) : null}
                          </td>
                          <td>{vinculo.parentesco}</td>
                          <td className="tabla__acciones">
                            <button
                              type="button"
                              className="boton boton--mini"
                              disabled={desvincular.isPending}
                              onClick={() => desvincular.mutate(vinculo.apoderado_id)}
                            >
                              Desvincular
                            </button>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                )}

                {listaApoderados.length > 0 ? (
                  <form className="formulario" onSubmit={alVincular}>
                    <label className="campo">
                      <span>Apoderado</span>
                      <select
                        value={apoderadoId}
                        onChange={(evento) => setApoderadoId(evento.target.value)}
                      >
                        {listaApoderados.map((apoderado) => (
                          <option key={apoderado.id} value={apoderado.id}>
                            {apoderado.apellidos}, {apoderado.nombres} ({apoderado.run})
                          </option>
                        ))}
                      </select>
                    </label>
                    <label className="campo">
                      <span>Parentesco</span>
                      <input
                        value={parentesco}
                        onChange={(evento) => setParentesco(evento.target.value)}
                        placeholder="Madre, Padre, Tutor…"
                        required
                        minLength={2}
                        maxLength={40}
                      />
                    </label>
                    <label className="campo">
                      <span>
                        <input
                          type="checkbox"
                          checked={titular}
                          onChange={(evento) => setTitular(evento.target.checked)}
                        />{" "}
                        Es titular
                      </span>
                    </label>
                    <Alerta error={vincular.error} />
                    <button
                      type="submit"
                      className="boton boton--primario"
                      disabled={vincular.isPending}
                    >
                      Vincular
                    </button>
                  </form>
                ) : (
                  <p className="texto-tenue">
                    Crea un apoderado para poder vincularlo.
                  </p>
                )}
              </>
            )}
          </section>
        </div>
      )}
    </div>
  );
}
