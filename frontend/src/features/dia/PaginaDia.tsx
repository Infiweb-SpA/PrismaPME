import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useEffect, useState, type FormEvent } from "react";

import { ErrorApi } from "../../shared/api/cliente";
import { listarCursos, listarEstudiantes } from "../academico/api";
import { listarAnios } from "../nucleo/api";
import { useEstablecimiento } from "../nucleo/contextoEstablecimiento";
import {
  actualizarResultadoDia,
  crearResultadoDia,
  eliminarResultadoDia,
  HITOS_DIA,
  listarResultadosDia,
  obtenerResumenDia,
  type HitoDia,
  type IndicadorDiaEntrada,
  type ResultadoDia,
} from "./api";

function mensajeDeError(error: unknown): string | null {
  if (!error) return null;
  if (error instanceof ErrorApi) return `${error.message}. ${error.detalle}`;
  return error instanceof Error ? error.message : "Ocurrió un error inesperado.";
}

function Alerta({ error }: { error: unknown }) {
  const mensaje = mensajeDeError(error);
  if (!mensaje) return null;
  return (
    <p className="alerta alerta--error" role="alert">
      {mensaje}
    </p>
  );
}

function parsearIndicadores(texto: string): IndicadorDiaEntrada[] {
  const lineas = texto
    .split("\n")
    .map((linea) => linea.trim())
    .filter(Boolean);
  return lineas.map((linea) => {
    const separador = linea.indexOf(":");
    if (separador <= 0) {
      throw new Error(
        `Línea de indicador inválida: "${linea}". Usa el formato Nombre: puntaje.`,
      );
    }
    const nombre = linea.slice(0, separador).trim();
    const valor = Number(linea.slice(separador + 1).trim().replace(",", "."));
    if (!nombre || Number.isNaN(valor)) {
      throw new Error(
        `Línea de indicador inválida: "${linea}". Usa el formato Nombre: puntaje.`,
      );
    }
    return { nombre, puntaje: valor };
  });
}

function textoDeIndicadores(resultado: ResultadoDia): string {
  return resultado.indicadores
    .map((indicador) => `${indicador.nombre}: ${indicador.puntaje}`)
    .join("\n");
}

function etiquetaHito(hito: HitoDia): string {
  return HITOS_DIA.find((item) => item.valor === hito)?.etiqueta ?? hito;
}

export function PaginaDia() {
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

  const cursos = useQuery({
    queryKey: ["cursos", establecimientoId, anioId],
    queryFn: () => listarCursos(establecimientoId, anioId),
    enabled: Boolean(seleccionado && anioId),
  });

  const [hito, setHito] = useState<HitoDia>("INICIAL");
  const [cursoFiltroId, setCursoFiltroId] = useState("");

  const estudiantes = useQuery({
    queryKey: ["estudiantes-dia", establecimientoId, anioId, cursoFiltroId],
    queryFn: () =>
      listarEstudiantes(establecimientoId, anioId, cursoFiltroId || undefined),
    enabled: Boolean(seleccionado && anioId),
  });
  const listaEstudiantes = estudiantes.data ?? [];

  const resultados = useQuery({
    queryKey: ["resultados-dia", establecimientoId, anioId, hito, cursoFiltroId],
    queryFn: () =>
      listarResultadosDia(establecimientoId, anioId, {
        hito,
        cursoId: cursoFiltroId || undefined,
      }),
    enabled: Boolean(seleccionado && anioId),
  });

  const resumen = useQuery({
    queryKey: ["resumen-dia", establecimientoId, anioId, hito],
    queryFn: () => obtenerResumenDia(establecimientoId, anioId, hito),
    enabled: Boolean(seleccionado && anioId),
  });

  const [editandoId, setEditandoId] = useState<string | null>(null);
  const [estudianteId, setEstudianteId] = useState("");
  const [hitoForm, setHitoForm] = useState<HitoDia>("INICIAL");
  const [puntajeGlobal, setPuntajeGlobal] = useState("");
  const [indicadoresTexto, setIndicadoresTexto] = useState("");

  useEffect(() => {
    if (editandoId) return;
    if (listaEstudiantes.some((item) => item.id === estudianteId)) return;
    setEstudianteId(listaEstudiantes[0]?.id ?? "");
  }, [editandoId, estudianteId, listaEstudiantes]);

  function limpiarFormulario() {
    setEditandoId(null);
    setPuntajeGlobal("");
    setIndicadoresTexto("");
    setHitoForm(hito);
  }

  function refrescar() {
    return Promise.all([
      consultas.invalidateQueries({
        queryKey: ["resultados-dia", establecimientoId, anioId],
      }),
      consultas.invalidateQueries({
        queryKey: ["resumen-dia", establecimientoId, anioId],
      }),
    ]);
  }

  const guardar = useMutation({
    mutationFn: () => {
      const indicadores = parsearIndicadores(indicadoresTexto);
      const global = puntajeGlobal.trim() === "" ? null : Number(puntajeGlobal.replace(",", "."));
      if (global !== null && Number.isNaN(global)) {
        throw new Error("El puntaje global debe ser numérico.");
      }
      if (editandoId) {
        return actualizarResultadoDia(establecimientoId, editandoId, {
          puntaje_global: global,
          indicadores,
        });
      }
      return crearResultadoDia(establecimientoId, {
        anio_escolar_id: anioId,
        estudiante_id: estudianteId,
        hito: hitoForm,
        puntaje_global: global,
        indicadores,
      });
    },
    onSuccess: async () => {
      limpiarFormulario();
      await refrescar();
    },
  });

  const eliminar = useMutation({
    mutationFn: (resultadoId: string) =>
      eliminarResultadoDia(establecimientoId, resultadoId),
    onSuccess: refrescar,
  });

  function editar(resultado: ResultadoDia) {
    setEditandoId(resultado.id);
    setEstudianteId(resultado.estudiante_id);
    setHitoForm(resultado.hito);
    setPuntajeGlobal(
      resultado.puntaje_global === null ? "" : String(resultado.puntaje_global),
    );
    setIndicadoresTexto(textoDeIndicadores(resultado));
  }

  function alEnviar(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault();
    guardar.mutate();
  }

  return (
    <div className="pagina__pila">
      <header className="pagina__cabecera">
        <div>
          <h2>Hitos DIA</h2>
          <p>
            Resultados de los 3 hitos anuales (inicial, intermedio y final) por
            estudiante y curso, con puntaje global y/o por indicador.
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
                <span>Hito</span>
                <select
                  value={hito}
                  onChange={(evento) => setHito(evento.target.value as HitoDia)}
                >
                  {HITOS_DIA.map((item) => (
                    <option key={item.valor} value={item.valor}>
                      {item.etiqueta}
                    </option>
                  ))}
                </select>
              </label>
              <label className="campo">
                <span>Curso</span>
                <select
                  value={cursoFiltroId}
                  onChange={(evento) => setCursoFiltroId(evento.target.value)}
                >
                  <option value="">Todos los cursos</option>
                  {(cursos.data ?? []).map((curso) => (
                    <option key={curso.id} value={curso.id}>
                      {curso.nombre}
                    </option>
                  ))}
                </select>
              </label>
            </div>
            {soloLectura ? (
              <p className="alerta alerta--info" role="status">
                El año escolar está cerrado: los resultados DIA son de solo lectura.
              </p>
            ) : null}
          </section>

          <section className="tarjeta">
            <h3>Resumen por curso — {etiquetaHito(hito)}</h3>
            <Alerta error={resumen.error} />
            <table className="tabla">
              <thead>
                <tr>
                  <th>Curso</th>
                  <th>Con resultado</th>
                  <th>Promedio global</th>
                </tr>
              </thead>
              <tbody>
                {(resumen.data ?? []).map((fila) => (
                  <tr key={fila.curso_id}>
                    <td>{fila.curso}</td>
                    <td>
                      {fila.con_resultado}/{fila.total_estudiantes}
                    </td>
                    <td>
                      {fila.promedio_global === null
                        ? "—"
                        : fila.promedio_global.toFixed(2)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </section>

          <section className="tarjeta">
            <h3>
              {editandoId ? "Editar resultado DIA" : "Registrar resultado DIA"}
            </h3>
            <form onSubmit={alEnviar} className="pagina__pila">
              <div className="rejilla rejilla--dos">
                <label className="campo">
                  <span>Estudiante</span>
                  <select
                    value={estudianteId}
                    disabled={Boolean(editandoId)}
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
                  <span>Hito del resultado</span>
                  <select
                    value={hitoForm}
                    disabled={Boolean(editandoId)}
                    onChange={(evento) =>
                      setHitoForm(evento.target.value as HitoDia)
                    }
                  >
                    {HITOS_DIA.map((item) => (
                      <option key={item.valor} value={item.valor}>
                        {item.etiqueta}
                      </option>
                    ))}
                  </select>
                </label>
                <label className="campo">
                  <span>Puntaje global (0-100)</span>
                  <input
                    value={puntajeGlobal}
                    inputMode="decimal"
                    onChange={(evento) => setPuntajeGlobal(evento.target.value)}
                    placeholder="72,5"
                  />
                </label>
              </div>
              <label className="campo">
                <span>Indicadores (uno por línea: Nombre: puntaje)</span>
                <textarea
                  rows={3}
                  value={indicadoresTexto}
                  onChange={(evento) => setIndicadoresTexto(evento.target.value)}
                  placeholder={"Lectura: 80\nMatemática: 65"}
                />
              </label>
              <Alerta error={guardar.error} />
              <div className="tabla__acciones">
                <button
                  type="submit"
                  className="boton boton--primario"
                  disabled={soloLectura || guardar.isPending || !estudianteId}
                >
                  {editandoId ? "Guardar cambios" : "Registrar resultado"}
                </button>
                {editandoId ? (
                  <button
                    type="button"
                    className="boton boton--secundario"
                    onClick={limpiarFormulario}
                  >
                    Cancelar edición
                  </button>
                ) : null}
              </div>
            </form>
          </section>

          <section className="tarjeta">
            <h3>Resultados del hito</h3>
            <Alerta error={resultados.error} />
            <Alerta error={eliminar.error} />
            {(resultados.data ?? []).length === 0 ? (
              <p className="texto-tenue">
                No hay resultados DIA registrados con estos filtros.
              </p>
            ) : (
              <table className="tabla">
                <thead>
                  <tr>
                    <th>Estudiante</th>
                    <th>RUN</th>
                    <th>Curso</th>
                    <th>Hito</th>
                    <th>Global</th>
                    <th>Indicadores</th>
                    <th>Acciones</th>
                  </tr>
                </thead>
                <tbody>
                  {(resultados.data ?? []).map((resultado) => (
                    <tr key={resultado.id}>
                      <td>
                        {resultado.apellidos}, {resultado.nombres}
                      </td>
                      <td>{resultado.run}</td>
                      <td>{resultado.curso}</td>
                      <td>{etiquetaHito(resultado.hito)}</td>
                      <td>
                        {resultado.puntaje_global === null
                          ? "—"
                          : resultado.puntaje_global}
                      </td>
                      <td>
                        {resultado.indicadores.length === 0
                          ? "—"
                          : resultado.indicadores
                              .map((item) => `${item.nombre}: ${item.puntaje}`)
                              .join(" · ")}
                      </td>
                      <td className="tabla__acciones">
                        <button
                          type="button"
                          className="boton boton--mini"
                          disabled={soloLectura}
                          onClick={() => editar(resultado)}
                        >
                          Editar
                        </button>
                        <button
                          type="button"
                          className="boton boton--mini"
                          disabled={soloLectura || eliminar.isPending}
                          onClick={() => eliminar.mutate(resultado.id)}
                        >
                          Eliminar
                        </button>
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
