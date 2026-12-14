import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useEffect, useState, type ChangeEvent } from "react";

import { ErrorApi } from "../../shared/api/cliente";
import { listarAnios } from "../nucleo/api";
import { useEstablecimiento } from "../nucleo/contextoEstablecimiento";
import {
  confirmarImportacion,
  crearPlantilla,
  detectarColumnas,
  eliminarPlantilla,
  listarIngestas,
  listarPlantillas,
  previsualizarImportacion,
  type CampoDestino,
  type Mapeo,
} from "./api";

const CAMPOS: { campo: CampoDestino; etiqueta: string; obligatorio?: boolean }[] = [
  { campo: "run", etiqueta: "RUN", obligatorio: true },
  { campo: "periodo", etiqueta: "Periodo" },
  { campo: "asignatura", etiqueta: "Asignatura" },
  { campo: "nota", etiqueta: "Nota" },
  { campo: "asistencia", etiqueta: "Asistencia (%)" },
  { campo: "anotacion", etiqueta: "Anotación" },
];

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

export function PaginaImportaciones() {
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

  const plantillas = useQuery({
    queryKey: ["plantillas-importacion", establecimientoId],
    queryFn: () => listarPlantillas(establecimientoId),
    enabled: Boolean(seleccionado),
  });

  const ingestas = useQuery({
    queryKey: ["ingestas-appoderado", establecimientoId, anioId],
    queryFn: () => listarIngestas(establecimientoId, anioId),
    enabled: Boolean(seleccionado && anioId),
  });

  const [archivo, setArchivo] = useState<File | null>(null);
  const [columnas, setColumnas] = useState<string[]>([]);
  const [mapeo, setMapeo] = useState<Mapeo>({});
  const [plantillaId, setPlantillaId] = useState("");
  const [nombrePlantilla, setNombrePlantilla] = useState("");

  const columnasDetectadas = useMutation({
    mutationFn: (elegido: File) => detectarColumnas(establecimientoId, elegido),
    onSuccess: (datos, elegido) => {
      setColumnas(datos.columnas);
      const inicial: Mapeo = {};
      if (datos.columnas.includes("RUN")) inicial.run = "RUN";
      setMapeo(plantillaId ? mapeo : inicial);
      setArchivo(elegido);
    },
  });

  function alElegirArchivo(evento: ChangeEvent<HTMLInputElement>) {
    const elegido = evento.target.files?.[0];
    if (!elegido) return;
    setArchivo(elegido);
    setColumnas([]);
    columnasDetectadas.mutate(elegido);
  }

  function alElegirPlantilla(id: string) {
    setPlantillaId(id);
    const plantilla = (plantillas.data ?? []).find((item) => item.id === id);
    if (plantilla) {
      setMapeo({ ...plantilla.mapeo });
    }
  }

  const mapeoLimpio: Mapeo = {};
  for (const [campo, columna] of Object.entries(mapeo)) {
    if (columna) mapeoLimpio[campo as CampoDestino] = columna;
  }

  const guardarPlantilla = useMutation({
    mutationFn: () =>
      crearPlantilla(establecimientoId, {
        nombre: nombrePlantilla,
        descripcion: "",
        mapeo: mapeoLimpio,
      }),
    onSuccess: async (creada) => {
      setNombrePlantilla("");
      setPlantillaId(creada.id);
      await consultas.invalidateQueries({
        queryKey: ["plantillas-importacion", establecimientoId],
      });
    },
  });

  const borrarPlantilla = useMutation({
    mutationFn: (id: string) => eliminarPlantilla(establecimientoId, id),
    onSuccess: async (_datos, id) => {
      if (plantillaId === id) {
        setPlantillaId("");
      }
      await consultas.invalidateQueries({
        queryKey: ["plantillas-importacion", establecimientoId],
      });
    },
  });

  const previsualizar = useMutation({
    mutationFn: () =>
      previsualizarImportacion(establecimientoId, {
        archivo: archivo as File,
        anioEscolarId: anioId,
        mapeo: mapeoLimpio,
      }),
  });

  const confirmar = useMutation({
    mutationFn: () =>
      confirmarImportacion(establecimientoId, {
        archivo: archivo as File,
        anioEscolarId: anioId,
        mapeo: mapeoLimpio,
        plantillaId: plantillaId || undefined,
      }),
    onSuccess: async () => {
      await consultas.invalidateQueries({
        queryKey: ["ingestas-appoderado", establecimientoId, anioId],
      });
    },
  });

  const previa = previsualizar.data;
  const puedeConfirmar = Boolean(
    previa && previa.validas > 0 && previa.invalidas === 0 && archivo,
  );

  return (
    <div className="pagina__pila">
      <header className="pagina__cabecera">
        <div>
          <h2>Importación Appoderado</h2>
          <p>
            Carga archivos CSV o XLSX con mapeo flexible de columnas, plantillas
            reutilizables y previsualización antes de guardar.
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
                <span>Archivo CSV o XLSX</span>
                <input
                  type="file"
                  accept=".csv,.xlsx"
                  onChange={alElegirArchivo}
                />
              </label>
            </div>
            <Alerta error={columnasDetectadas.error} />
            {columnas.length > 0 ? (
              <p className="texto-tenue">
                Columnas detectadas: {columnas.join(", ")}
              </p>
            ) : null}
          </section>

          {archivo ? (
            <div className="rejilla rejilla--dos">
              <section className="tarjeta">
                <h3>Mapeo de columnas</h3>
                <label className="campo">
                  <span>Plantilla</span>
                  <select
                    value={plantillaId}
                    onChange={(evento) => alElegirPlantilla(evento.target.value)}
                  >
                    <option value="">Sin plantilla</option>
                    {(plantillas.data ?? []).map((plantilla) => (
                      <option key={plantilla.id} value={plantilla.id}>
                        {plantilla.nombre}
                      </option>
                    ))}
                  </select>
                </label>
                {CAMPOS.map(({ campo, etiqueta, obligatorio }) => (
                  <label className="campo" key={campo}>
                    <span>
                      {etiqueta}
                      {obligatorio ? " (obligatorio)" : ""}
                    </span>
                    <select
                      value={mapeo[campo] ?? ""}
                      onChange={(evento) =>
                        setMapeo({ ...mapeo, [campo]: evento.target.value })
                      }
                    >
                      <option value="">(ninguna)</option>
                      {columnas.map((columna) => (
                        <option key={columna} value={columna}>
                          {columna}
                        </option>
                      ))}
                    </select>
                  </label>
                ))}
                <div className="tabla__acciones">
                  <button
                    type="button"
                    className="boton boton--secundario"
                    disabled={previsualizar.isPending}
                    onClick={() => previsualizar.mutate()}
                  >
                    Previsualizar
                  </button>
                </div>
                <Alerta error={previsualizar.error} />

                <label className="campo">
                  <span>Guardar mapeo como plantilla</span>
                  <input
                    value={nombrePlantilla}
                    onChange={(evento) => setNombrePlantilla(evento.target.value)}
                    placeholder="Notas semestrales"
                  />
                </label>
                <div className="tabla__acciones">
                  <button
                    type="button"
                    className="boton boton--secundario"
                    disabled={nombrePlantilla.trim().length < 2 || guardarPlantilla.isPending}
                    onClick={() => guardarPlantilla.mutate()}
                  >
                    Guardar plantilla
                  </button>
                  {plantillaId ? (
                    <button
                      type="button"
                      className="boton boton--mini"
                      disabled={borrarPlantilla.isPending}
                      onClick={() => borrarPlantilla.mutate(plantillaId)}
                    >
                      Eliminar plantilla
                    </button>
                  ) : null}
                </div>
                <Alerta error={guardarPlantilla.error} />
                <Alerta error={borrarPlantilla.error} />
              </section>

              <section className="tarjeta">
                <h3>Previsualización</h3>
                {!previa ? (
                  <p className="texto-tenue">
                    Elige un archivo y presiona Previsualizar. No se guarda nada hasta
                    confirmar.
                  </p>
                ) : (
                  <>
                    <p className="texto-tenue">
                      {previa.total_filas} fila(s): {previa.validas} válida(s) y{" "}
                      {previa.invalidas} inválida(s).
                    </p>
                    <table className="tabla">
                      <thead>
                        <tr>
                          <th>#</th>
                          <th>RUN</th>
                          <th>Estudiante</th>
                          <th>Asignatura</th>
                          <th>Nota</th>
                          <th>Asist.</th>
                          <th>Errores</th>
                        </tr>
                      </thead>
                      <tbody>
                        {previa.filas.slice(0, 50).map((fila) => (
                          <tr key={fila.numero}>
                            <td>{fila.numero}</td>
                            <td>{fila.run}</td>
                            <td>{fila.estudiante ?? "—"}</td>
                            <td>{fila.asignatura || "—"}</td>
                            <td>{fila.nota ?? "—"}</td>
                            <td>{fila.asistencia ?? "—"}</td>
                            <td>
                              {fila.valida ? "—" : fila.errores.join(" ")}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                    <Alerta error={confirmar.error} />
                    {confirmar.isSuccess ? (
                      <p className="alerta alerta--info" role="status">
                        Importación lista: {confirmar.data.registros_creados} registro(s)
                        importado(s).
                      </p>
                    ) : null}
                    <button
                      type="button"
                      className="boton boton--primario"
                      disabled={!puedeConfirmar || confirmar.isPending}
                      onClick={() => confirmar.mutate()}
                    >
                      Confirmar importación
                    </button>
                  </>
                )}
              </section>
            </div>
          ) : null}

          <section className="tarjeta">
            <h3>Importaciones del año</h3>
            <Alerta error={ingestas.error} />
            {ingestas.data && ingestas.data.length === 0 ? (
              <p className="texto-tenue">Todavía no hay importaciones en este año.</p>
            ) : null}
            {ingestas.data && ingestas.data.length > 0 ? (
              <table className="tabla">
                <thead>
                  <tr>
                    <th>Archivo</th>
                    <th>Filas</th>
                    <th>Registros</th>
                    <th>Fecha</th>
                  </tr>
                </thead>
                <tbody>
                  {ingestas.data.map((ingesta) => (
                    <tr key={ingesta.id}>
                      <td>{ingesta.nombre_archivo}</td>
                      <td>{ingesta.total_filas}</td>
                      <td>{ingesta.registros_creados}</td>
                      <td>
                        {new Date(ingesta.creado_en).toLocaleString("es-CL")}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            ) : null}
          </section>
        </>
      )}
    </div>
  );
}
