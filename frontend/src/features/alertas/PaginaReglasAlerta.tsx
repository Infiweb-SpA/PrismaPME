import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useEffect, useState, type FormEvent } from "react";

import { ErrorApi } from "../../shared/api/cliente";
import { listarAnios } from "../nucleo/api";
import { useEstablecimiento } from "../nucleo/contextoEstablecimiento";
import {
  actualizarReglaAlerta,
  crearReglaAlerta,
  DESTINATARIOS_ALERTA,
  eliminarReglaAlerta,
  listarReglasAlerta,
  OPERADORES_ALERTA,
  TIPOS_ALERTA,
  type DestinatarioAlerta,
  type OperadorAlerta,
  type ReglaAlerta,
  type TipoAlerta,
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

function etiquetaTipo(tipo: TipoAlerta): string {
  return TIPOS_ALERTA.find((item) => item.valor === tipo)?.etiqueta ?? tipo;
}

function etiquetaOperador(operador: OperadorAlerta): string {
  return (
    OPERADORES_ALERTA.find((item) => item.valor === operador)?.etiqueta ??
    operador
  );
}

function etiquetaDestinatario(destinatario: DestinatarioAlerta): string {
  return (
    DESTINATARIOS_ALERTA.find((item) => item.valor === destinatario)
      ?.etiqueta ?? destinatario
  );
}

export function PaginaReglasAlerta() {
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

  const [tipoFiltro, setTipoFiltro] = useState<TipoAlerta | "">("");
  const reglas = useQuery({
    queryKey: ["reglas-alerta", establecimientoId, anioId, tipoFiltro],
    queryFn: () =>
      listarReglasAlerta(establecimientoId, {
        anioEscolarId: anioId,
        tipo: tipoFiltro || undefined,
      }),
    enabled: Boolean(seleccionado && anioId),
  });

  const [editandoId, setEditandoId] = useState<string | null>(null);
  const [nombre, setNombre] = useState("");
  const [descripcion, setDescripcion] = useState("");
  const [tipo, setTipo] = useState<TipoAlerta>("BRECHA_ACADEMICA");
  const [operador, setOperador] = useState<OperadorAlerta>("MENOR_O_IGUAL");
  const [umbral, setUmbral] = useState("50");
  const [destinatario, setDestinatario] = useState<DestinatarioAlerta>("UTP");
  const [activa, setActiva] = useState(true);

  function limpiarFormulario() {
    setEditandoId(null);
    setNombre("");
    setDescripcion("");
    setTipo("BRECHA_ACADEMICA");
    setOperador("MENOR_O_IGUAL");
    setUmbral("50");
    setDestinatario("UTP");
    setActiva(true);
  }

  function refrescar() {
    return consultas.invalidateQueries({
      queryKey: ["reglas-alerta", establecimientoId, anioId],
    });
  }

  const guardar = useMutation({
    mutationFn: () => {
      const valor = Number(umbral.trim().replace(",", "."));
      if (umbral.trim() === "" || Number.isNaN(valor) || valor < 0 || valor > 100) {
        throw new Error("El umbral debe ser un número entre 0 y 100.");
      }
      const base = {
        nombre,
        descripcion,
        tipo,
        operador,
        umbral: valor,
        destinatario,
        activa,
      };
      if (editandoId) {
        return actualizarReglaAlerta(establecimientoId, editandoId, base);
      }
      return crearReglaAlerta(establecimientoId, {
        anio_escolar_id: anioId,
        ...base,
      });
    },
    onSuccess: async () => {
      limpiarFormulario();
      await refrescar();
    },
  });

  const alternarActiva = useMutation({
    mutationFn: (regla: ReglaAlerta) =>
      actualizarReglaAlerta(establecimientoId, regla.id, {
        activa: !regla.activa,
      }),
    onSuccess: refrescar,
  });

  const eliminar = useMutation({
    mutationFn: (regla: ReglaAlerta) =>
      eliminarReglaAlerta(establecimientoId, regla.id),
    onSuccess: refrescar,
  });

  function editar(regla: ReglaAlerta) {
    setEditandoId(regla.id);
    setNombre(regla.nombre);
    setDescripcion(regla.descripcion);
    setTipo(regla.tipo);
    setOperador(regla.operador);
    setUmbral(String(regla.umbral));
    setDestinatario(regla.destinatario);
    setActiva(regla.activa);
  }

  function alEnviar(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault();
    guardar.mutate();
  }

  return (
    <div className="pagina__pila">
      <header className="pagina__cabecera">
        <div>
          <h2>Reglas de alerta</h2>
          <p>
            Configura umbral, tipo, destinatario y activación anual de las reglas
            que evaluará el motor de alertas.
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
                    limpiarFormulario();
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
            </div>
            {soloLectura ? (
              <p className="alerta alerta--info" role="status">
                El año escolar está cerrado: las reglas de alerta son de solo lectura.
              </p>
            ) : null}
          </section>

          <section className="tarjeta">
            <h3>{editandoId ? "Editar regla de alerta" : "Nueva regla de alerta"}</h3>
            <form onSubmit={alEnviar} className="pagina__pila">
              <div className="rejilla rejilla--dos">
                <label className="campo">
                  <span>Nombre</span>
                  <input
                    value={nombre}
                    onChange={(evento) => setNombre(evento.target.value)}
                    placeholder="Alerta de asistencia"
                  />
                </label>
                <label className="campo">
                  <span>Tipo</span>
                  <select
                    value={tipo}
                    onChange={(evento) =>
                      setTipo(evento.target.value as TipoAlerta)
                    }
                  >
                    {TIPOS_ALERTA.map((item) => (
                      <option key={item.valor} value={item.valor}>
                        {item.etiqueta}
                      </option>
                    ))}
                  </select>
                </label>
                <label className="campo">
                  <span>Operador</span>
                  <select
                    value={operador}
                    onChange={(evento) =>
                      setOperador(evento.target.value as OperadorAlerta)
                    }
                  >
                    {OPERADORES_ALERTA.map((item) => (
                      <option key={item.valor} value={item.valor}>
                        {item.etiqueta}
                      </option>
                    ))}
                  </select>
                </label>
                <label className="campo">
                  <span>Umbral (0-100)</span>
                  <input
                    value={umbral}
                    inputMode="decimal"
                    onChange={(evento) => setUmbral(evento.target.value)}
                  />
                </label>
                <label className="campo">
                  <span>Destinatario</span>
                  <select
                    value={destinatario}
                    onChange={(evento) =>
                      setDestinatario(evento.target.value as DestinatarioAlerta)
                    }
                  >
                    {DESTINATARIOS_ALERTA.map((item) => (
                      <option key={item.valor} value={item.valor}>
                        {item.etiqueta}
                      </option>
                    ))}
                  </select>
                </label>
                <label className="campo">
                  <span>Estado</span>
                  <input
                    type="checkbox"
                    checked={activa}
                    onChange={(evento) => setActiva(evento.target.checked)}
                  />
                </label>
              </div>
              <label className="campo">
                <span>Descripción</span>
                <textarea
                  rows={2}
                  value={descripcion}
                  onChange={(evento) => setDescripcion(evento.target.value)}
                  placeholder="Cuándo y por qué se genera esta alerta"
                />
              </label>
              <Alerta error={guardar.error} />
              <div className="tabla__acciones">
                <button
                  type="submit"
                  className="boton boton--primario"
                  disabled={soloLectura || guardar.isPending}
                >
                  {editandoId ? "Guardar cambios" : "Crear regla"}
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
            <h3>Reglas del año</h3>
            <Alerta error={reglas.error} />
            <Alerta error={alternarActiva.error} />
            <Alerta error={eliminar.error} />
            {(reglas.data ?? []).length === 0 ? (
              <p className="texto-tenue">
                No hay reglas de alerta configuradas para este filtro.
              </p>
            ) : (
              <table className="tabla">
                <thead>
                  <tr>
                    <th>Nombre</th>
                    <th>Tipo</th>
                    <th>Condición</th>
                    <th>Destinatario</th>
                    <th>Estado</th>
                    <th>Acciones</th>
                  </tr>
                </thead>
                <tbody>
                  {(reglas.data ?? []).map((regla) => (
                    <tr key={regla.id}>
                      <td>
                        <strong>{regla.nombre}</strong>
                        {regla.descripcion ? (
                          <div className="texto-tenue">{regla.descripcion}</div>
                        ) : null}
                      </td>
                      <td>{etiquetaTipo(regla.tipo)}</td>
                      <td>
                        {etiquetaOperador(regla.operador)} {regla.umbral}
                      </td>
                      <td>{etiquetaDestinatario(regla.destinatario)}</td>
                      <td>
                        <span
                          className={
                            regla.activa
                              ? "insignia insignia--activo"
                              : "insignia insignia--cerrado"
                          }
                        >
                          {regla.activa ? "Activa" : "Inactiva"}
                        </span>
                      </td>
                      <td className="tabla__acciones">
                        <button
                          type="button"
                          className="boton boton--mini"
                          disabled={soloLectura}
                          onClick={() => editar(regla)}
                        >
                          Editar
                        </button>
                        <button
                          type="button"
                          className="boton boton--mini"
                          disabled={soloLectura || alternarActiva.isPending}
                          onClick={() => alternarActiva.mutate(regla)}
                        >
                          {regla.activa ? "Desactivar" : "Activar"}
                        </button>
                        <button
                          type="button"
                          className="boton boton--mini"
                          disabled={soloLectura || eliminar.isPending}
                          onClick={() => eliminar.mutate(regla)}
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
