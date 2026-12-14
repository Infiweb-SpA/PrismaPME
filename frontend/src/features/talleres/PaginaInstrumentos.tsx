import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useEffect, useState, type FormEvent } from "react";

import { ErrorApi } from "../../shared/api/cliente";
import { listarAnios } from "../nucleo/api";
import { useEstablecimiento } from "../nucleo/contextoEstablecimiento";
import {
  crearInstrumento,
  crearVersionInstrumento,
  definirVersionInstrumento,
  eliminarInstrumento,
  enviarVersionRevision,
  listarInstrumentos,
  listarTalleres,
  obtenerVersionInstrumento,
  revisarVersion,
  type EstadoVersion,
  type TipoInstrumento,
} from "./api";

type NivelForm = { nombre: string; descripcion: string; puntaje: number };
type CriterioForm = {
  nombre: string;
  descripcion: string;
  puntaje_maximo: number;
  niveles: NivelForm[];
};

const ETIQUETA_ESTADO: Record<EstadoVersion, string> = {
  BORRADOR: "Borrador",
  EN_REVISION: "En revisión",
  OBSERVADO: "Observado",
  VALIDADO: "Validado",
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

export function PaginaInstrumentos() {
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

  const talleres = useQuery({
    queryKey: ["talleres", establecimientoId, anioId],
    queryFn: () => listarTalleres(establecimientoId, anioId),
    enabled: Boolean(seleccionado && anioId),
  });
  const listaTalleres = talleres.data ?? [];
  const [tallerId, setTallerId] = useState("");
  useEffect(() => {
    if (tallerId && listaTalleres.some((t) => t.id === tallerId)) return;
    setTallerId(listaTalleres[0]?.id ?? "");
  }, [listaTalleres, tallerId]);

  const instrumentos = useQuery({
    queryKey: ["instrumentos", establecimientoId, tallerId],
    queryFn: () => listarInstrumentos(establecimientoId, tallerId),
    enabled: Boolean(seleccionado && tallerId),
  });
  const listaInstrumentos = instrumentos.data ?? [];
  const [instrumentoId, setInstrumentoId] = useState("");
  useEffect(() => {
    if (
      instrumentoId &&
      listaInstrumentos.some((i) => i.id === instrumentoId)
    ) {
      return;
    }
    setInstrumentoId(listaInstrumentos[0]?.id ?? "");
  }, [listaInstrumentos, instrumentoId]);
  const instrumento =
    listaInstrumentos.find((item) => item.id === instrumentoId) ?? null;

  const [versionId, setVersionId] = useState("");
  useEffect(() => {
    if (!instrumento) {
      setVersionId("");
      return;
    }
    if (instrumento.versiones.some((v) => v.id === versionId)) return;
    const ultima = instrumento.versiones[instrumento.versiones.length - 1];
    setVersionId(ultima?.id ?? "");
  }, [instrumento, versionId]);
  const version = instrumento?.versiones.find((v) => v.id === versionId) ?? null;

  const detalle = useQuery({
    queryKey: ["version-instrumento", establecimientoId, instrumentoId, versionId],
    queryFn: () =>
      obtenerVersionInstrumento(establecimientoId, instrumentoId, versionId),
    enabled: Boolean(seleccionado && instrumentoId && versionId),
  });

  const [nuevo, setNuevo] = useState({
    nombre: "",
    tipo: "CHECKLIST" as TipoInstrumento,
    descripcion: "",
  });
  const [criterios, setCriterios] = useState<CriterioForm[]>([]);
  const [observacionesRevision, setObservacionesRevision] = useState("");

  useEffect(() => {
    if (!detalle.data) return;
    setCriterios(
      detalle.data.criterios.map((criterio) => ({
        nombre: criterio.nombre,
        descripcion: criterio.descripcion,
        puntaje_maximo: criterio.puntaje_maximo,
        niveles: criterio.niveles.map((nivel) => ({
          nombre: nivel.nombre,
          descripcion: nivel.descripcion,
          puntaje: nivel.puntaje,
        })),
      })),
    );
  }, [detalle.data]);

  const editable = Boolean(
    version && version.estado === "BORRADOR" && !soloLectura && instrumento,
  );

  function refrescarInstrumentos() {
    return consultas.invalidateQueries({
      queryKey: ["instrumentos", establecimientoId, tallerId],
    });
  }

  const crear = useMutation({
    mutationFn: () =>
      crearInstrumento(establecimientoId, tallerId, {
        nombre: nuevo.nombre,
        tipo: nuevo.tipo,
        descripcion: nuevo.descripcion,
      }),
    onSuccess: async (creado) => {
      setNuevo({ nombre: "", tipo: "CHECKLIST", descripcion: "" });
      await refrescarInstrumentos();
      setInstrumentoId(creado.id);
      setVersionId(creado.versiones[0]?.id ?? "");
    },
  });

  const borrar = useMutation({
    mutationFn: () => eliminarInstrumento(establecimientoId, instrumentoId),
    onSuccess: async () => {
      await refrescarInstrumentos();
    },
  });

  const nuevaVersion = useMutation({
    mutationFn: () => crearVersionInstrumento(establecimientoId, instrumentoId),
    onSuccess: async (creada) => {
      await refrescarInstrumentos();
      setVersionId(creada.id);
      await consultas.invalidateQueries({
        queryKey: ["version-instrumento", establecimientoId, instrumentoId],
      });
    },
  });

  const guardar = useMutation({
    mutationFn: () =>
      definirVersionInstrumento(establecimientoId, instrumentoId, versionId, {
        criterios: criterios.map((criterio) => ({
          nombre: criterio.nombre,
          descripcion: criterio.descripcion,
          puntaje_maximo: Number(criterio.puntaje_maximo) || 0,
          niveles: criterio.niveles.map((nivel) => ({
            nombre: nivel.nombre,
            descripcion: nivel.descripcion,
            puntaje: Number(nivel.puntaje) || 0,
          })),
        })),
      }),
    onSuccess: async () => {
      await consultas.invalidateQueries({
        queryKey: ["version-instrumento", establecimientoId, instrumentoId, versionId],
      });
    },
  });

  const enviarRevision = useMutation({
    mutationFn: () =>
      enviarVersionRevision(establecimientoId, instrumentoId, versionId),
    onSuccess: async () => {
      await refrescarInstrumentos();
      await consultas.invalidateQueries({
        queryKey: ["version-instrumento", establecimientoId, instrumentoId, versionId],
      });
    },
  });

  const revisar = useMutation({
    mutationFn: (resultado: "OBSERVADO" | "VALIDADO") =>
      revisarVersion(establecimientoId, instrumentoId, versionId, {
        resultado,
        observaciones: observacionesRevision || undefined,
      }),
    onSuccess: async () => {
      setObservacionesRevision("");
      await refrescarInstrumentos();
      await consultas.invalidateQueries({
        queryKey: ["version-instrumento", establecimientoId, instrumentoId, versionId],
      });
    },
  });

  function alCrear(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault();
    crear.mutate();
  }

  function actualizarCriterio(indice: number, cambios: Partial<CriterioForm>) {
    setCriterios((actual) =>
      actual.map((criterio, posicion) =>
        posicion === indice ? { ...criterio, ...cambios } : criterio,
      ),
    );
  }

  function actualizarNivel(
    indiceCriterio: number,
    indiceNivel: number,
    cambios: Partial<NivelForm>,
  ) {
    setCriterios((actual) =>
      actual.map((criterio, posicion) =>
        posicion === indiceCriterio
          ? {
              ...criterio,
              niveles: criterio.niveles.map((nivel, posicionNivel) =>
                posicionNivel === indiceNivel ? { ...nivel, ...cambios } : nivel,
              ),
            }
          : criterio,
      ),
    );
  }

  return (
    <div className="pagina__pila">
      <header className="pagina__cabecera">
        <div>
          <h2>Instrumentos de evaluación</h2>
          <p>
            Checklists cuantificables y rúbricas por taller, con versiones. Cada
            versión nace en borrador y deja de editarse al salir de él.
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
                    setTallerId("");
                    setInstrumentoId("");
                    setVersionId("");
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
                <span>Taller o salida</span>
                <select
                  value={tallerId}
                  onChange={(evento) => {
                    setTallerId(evento.target.value);
                    setInstrumentoId("");
                    setVersionId("");
                  }}
                >
                  {listaTalleres.map((taller) => (
                    <option key={taller.id} value={taller.id}>
                      {taller.nombre}
                    </option>
                  ))}
                </select>
              </label>
            </div>
            {listaTalleres.length === 0 ? (
              <p className="texto-tenue">
                No hay talleres en este año. Créalos en la pantalla de Talleres.
              </p>
            ) : null}
          </section>

          {tallerId ? (
            <div className="rejilla rejilla--dos">
              <section className="tarjeta">
                <h3>Instrumentos del taller</h3>
                {!soloLectura ? (
                  <form className="formulario" onSubmit={alCrear}>
                    <label className="campo">
                      <span>Nombre</span>
                      <input
                        value={nuevo.nombre}
                        onChange={(evento) =>
                          setNuevo({ ...nuevo, nombre: evento.target.value })
                        }
                        required
                        minLength={2}
                      />
                    </label>
                    <label className="campo">
                      <span>Tipo</span>
                      <select
                        value={nuevo.tipo}
                        onChange={(evento) =>
                          setNuevo({
                            ...nuevo,
                            tipo: evento.target.value as TipoInstrumento,
                          })
                        }
                      >
                        <option value="CHECKLIST">Lista de cotejo</option>
                        <option value="RUBRICA">Rúbrica</option>
                      </select>
                    </label>
                    <label className="campo">
                      <span>Descripción (opcional)</span>
                      <input
                        value={nuevo.descripcion}
                        onChange={(evento) =>
                          setNuevo({ ...nuevo, descripcion: evento.target.value })
                        }
                      />
                    </label>
                    <Alerta error={crear.error} />
                    <button
                      type="submit"
                      className="boton boton--primario"
                      disabled={crear.isPending}
                    >
                      Crear instrumento
                    </button>
                  </form>
                ) : null}
                <Alerta error={instrumentos.error} />
                <Alerta error={borrar.error} />
                {instrumentos.data && instrumentos.data.length === 0 ? (
                  <p className="texto-tenue">Sin instrumentos todavía.</p>
                ) : null}
                {listaInstrumentos.length > 0 ? (
                  <table className="tabla">
                    <tbody>
                      {listaInstrumentos.map((item) => (
                        <tr key={item.id}>
                          <td>
                            <button
                              type="button"
                              className={`boton boton--mini ${
                                item.id === instrumentoId
                                  ? "boton--primario"
                                  : "boton--secundario"
                              }`}
                              onClick={() => {
                                setInstrumentoId(item.id);
                                setVersionId("");
                              }}
                            >
                              {item.nombre}
                            </button>
                            <span className="texto-tenue">
                              {" "}
                              · {item.tipo === "RUBRICA" ? "Rúbrica" : "Checklist"}
                            </span>
                          </td>
                          <td className="tabla__acciones">
                            {!soloLectura ? (
                              <button
                                type="button"
                                className="boton boton--mini"
                                disabled={borrar.isPending}
                                onClick={() => borrar.mutate()}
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
              </section>

              <section className="tarjeta">
                <h3>Versiones y definición</h3>
                {!instrumento ? (
                  <p className="texto-tenue">Selecciona un instrumento.</p>
                ) : (
                  <>
                    <div className="tabla__acciones">
                      {instrumento.versiones.map((item) => (
                        <button
                          key={item.id}
                          type="button"
                          className={`boton boton--mini ${
                            item.id === versionId
                              ? "boton--primario"
                              : "boton--secundario"
                          }`}
                          onClick={() => setVersionId(item.id)}
                        >
                          v{item.numero} · {ETIQUETA_ESTADO[item.estado]}
                        </button>
                      ))}
                      {!soloLectura ? (
                        <button
                          type="button"
                          className="boton boton--mini boton--secundario"
                          disabled={nuevaVersion.isPending}
                          onClick={() => nuevaVersion.mutate()}
                        >
                          Nueva versión
                        </button>
                      ) : null}
                    </div>
                    <Alerta error={nuevaVersion.error} />
                    <Alerta error={detalle.error} />
                    <Alerta error={guardar.error} />
                    <Alerta error={enviarRevision.error} />
                    <Alerta error={revisar.error} />
                    {version && !editable ? (
                      <p className="alerta alerta--info">
                        Esta versión está en {ETIQUETA_ESTADO[version.estado]} y es de
                        solo lectura. Crea una nueva versión para cambiarla.
                      </p>
                    ) : null}

                    {detalle.data ? (
                      <>
                        {detalle.data.enviada_por_nombre ? (
                          <p className="texto-tenue">
                            Enviada a revisión por {detalle.data.enviada_por_nombre}
                            {detalle.data.enviada_en
                              ? ` el ${new Date(detalle.data.enviada_en).toLocaleString("es-CL")}`
                              : ""}
                            .
                          </p>
                        ) : null}
                        {detalle.data.revisada_por_nombre ? (
                          <p className="texto-tenue">
                            Revisada por {detalle.data.revisada_por_nombre}
                            {detalle.data.revisada_en
                              ? ` el ${new Date(detalle.data.revisada_en).toLocaleString("es-CL")}`
                              : ""}
                            .
                          </p>
                        ) : null}
                        {detalle.data.observaciones ? (
                          <p className="alerta alerta--info">
                            Observaciones: {detalle.data.observaciones}
                          </p>
                        ) : null}
                      </>
                    ) : null}

                    {version?.estado === "EN_REVISION" && !soloLectura ? (
                      <div className="estandares__bloque">
                        <label className="campo">
                          <span>Observaciones de revisión</span>
                          <textarea
                            value={observacionesRevision}
                            onChange={(evento) =>
                              setObservacionesRevision(evento.target.value)
                            }
                            rows={2}
                            placeholder="Obligatorias si observas la versión"
                          />
                        </label>
                        <div className="tabla__acciones">
                          <button
                            type="button"
                            className="boton boton--primario"
                            disabled={revisar.isPending}
                            onClick={() => revisar.mutate("VALIDADO")}
                          >
                            Validar
                          </button>
                          <button
                            type="button"
                            className="boton boton--secundario"
                            disabled={revisar.isPending}
                            onClick={() => revisar.mutate("OBSERVADO")}
                          >
                            Observar
                          </button>
                        </div>
                      </div>
                    ) : null}

                    {detalle.isPending ? (
                      <p className="texto-tenue">Cargando versión…</p>
                    ) : null}

                    {editable ? (
                      <>
                        {criterios.map((criterio, indiceCriterio) => (
                          <div className="estandares__bloque" key={indiceCriterio}>
                            <div className="rejilla rejilla--dos">
                              <label className="campo">
                                <span>Criterio {indiceCriterio + 1}</span>
                                <input
                                  aria-label={`Nombre criterio ${indiceCriterio + 1}`}
                                  value={criterio.nombre}
                                  onChange={(evento) =>
                                    actualizarCriterio(indiceCriterio, {
                                      nombre: evento.target.value,
                                    })
                                  }
                                />
                              </label>
                              <label className="campo">
                                <span>Puntaje máximo</span>
                                <input
                                  type="number"
                                  min={1}
                                  aria-label={`Puntaje máximo criterio ${indiceCriterio + 1}`}
                                  value={criterio.puntaje_maximo}
                                  onChange={(evento) =>
                                    actualizarCriterio(indiceCriterio, {
                                      puntaje_maximo: Number(evento.target.value),
                                    })
                                  }
                                />
                              </label>
                            </div>
                            {instrumento.tipo === "RUBRICA"
                              ? criterio.niveles.map((nivel, indiceNivel) => (
                                  <div
                                    className="rejilla rejilla--dos"
                                    key={indiceNivel}
                                  >
                                    <label className="campo">
                                      <span>Nivel {indiceNivel + 1}</span>
                                      <input
                                        aria-label={`Nivel ${indiceCriterio + 1}.${indiceNivel + 1}`}
                                        value={nivel.nombre}
                                        onChange={(evento) =>
                                          actualizarNivel(
                                            indiceCriterio,
                                            indiceNivel,
                                            { nombre: evento.target.value },
                                          )
                                        }
                                      />
                                    </label>
                                    <label className="campo">
                                      <span>Puntaje</span>
                                      <input
                                        type="number"
                                        min={0}
                                        aria-label={`Puntaje nivel ${indiceCriterio + 1}.${indiceNivel + 1}`}
                                        value={nivel.puntaje}
                                        onChange={(evento) =>
                                          actualizarNivel(
                                            indiceCriterio,
                                            indiceNivel,
                                            { puntaje: Number(evento.target.value) },
                                          )
                                        }
                                      />
                                    </label>
                                  </div>
                                ))
                              : null}
                            <div className="tabla__acciones">
                              {instrumento.tipo === "RUBRICA" ? (
                                <button
                                  type="button"
                                  className="boton boton--mini boton--secundario"
                                  onClick={() =>
                                    actualizarCriterio(indiceCriterio, {
                                      niveles: [
                                        ...criterio.niveles,
                                        { nombre: "", descripcion: "", puntaje: 0 },
                                      ],
                                    })
                                  }
                                >
                                  Agregar nivel
                                </button>
                              ) : null}
                              <button
                                type="button"
                                className="boton boton--mini boton--fantasma"
                                onClick={() =>
                                  setCriterios((actual) =>
                                    actual.filter((_, posicion) => posicion !== indiceCriterio),
                                  )
                                }
                              >
                                Quitar criterio
                              </button>
                            </div>
                          </div>
                        ))}
                        <div className="tabla__acciones">
                          <button
                            type="button"
                            className="boton boton--secundario"
                            onClick={() =>
                              setCriterios((actual) => [
                                ...actual,
                                {
                                  nombre: "",
                                  descripcion: "",
                                  puntaje_maximo: 10,
                                  niveles:
                                    instrumento.tipo === "RUBRICA"
                                      ? [
                                          { nombre: "Logrado", descripcion: "", puntaje: 10 },
                                          { nombre: "En desarrollo", descripcion: "", puntaje: 5 },
                                          { nombre: "Inicial", descripcion: "", puntaje: 0 },
                                        ]
                                      : [],
                                },
                              ])
                            }
                          >
                            Agregar criterio
                          </button>
                          <button
                            type="button"
                            className="boton boton--primario"
                            disabled={guardar.isPending}
                            onClick={() => guardar.mutate()}
                          >
                            Guardar definición
                          </button>
                          <button
                            type="button"
                            className="boton boton--secundario"
                            disabled={enviarRevision.isPending}
                            onClick={() => enviarRevision.mutate()}
                          >
                            Enviar a revisión
                          </button>
                        </div>
                      </>
                    ) : detalle.data ? (
                      <table className="tabla">
                        <thead>
                          <tr>
                            <th>Criterio</th>
                            <th>Puntaje máx.</th>
                            <th>Niveles</th>
                          </tr>
                        </thead>
                        <tbody>
                          {detalle.data.criterios.map((criterio) => (
                            <tr key={criterio.id}>
                              <td>{criterio.nombre}</td>
                              <td>{criterio.puntaje_maximo}</td>
                              <td>
                                {criterio.niveles.length
                                  ? criterio.niveles
                                      .map((nivel) => `${nivel.nombre} (${nivel.puntaje})`)
                                      .join(" · ")
                                  : "—"}
                              </td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    ) : null}
                  </>
                )}
              </section>
            </div>
          ) : null}
        </>
      )}
    </div>
  );
}
