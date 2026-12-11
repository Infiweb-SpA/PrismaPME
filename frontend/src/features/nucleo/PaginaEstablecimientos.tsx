import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useEffect, useState, type FormEvent } from "react";

import { ErrorApi } from "../../shared/api/cliente";
import {
  activarAnio,
  cerrarAnio,
  crearAnio,
  crearEstablecimiento,
  listarAnios,
  listarEstablecimientos,
  type AnioEscolar,
  type EstadoAnio,
} from "./api";

const ETIQUETA_ESTADO: Record<EstadoAnio, string> = {
  PLANIFICACION: "Planificación",
  ACTIVO: "Activo",
  CERRADO: "Cerrado",
};

function mensajeDeError(error: unknown): string | null {
  if (!error) {
    return null;
  }
  if (error instanceof ErrorApi) {
    return `${error.message}. ${error.detalle}`;
  }
  if (error instanceof Error) {
    return error.message;
  }
  return "Ocurrió un error inesperado.";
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

function fecha(valor: string | null): string {
  if (!valor) {
    return "—";
  }
  const [anio, mes, dia] = valor.split("-");
  return `${dia}/${mes}/${anio}`;
}

export function PaginaEstablecimientos() {
  const consultas = useQueryClient();
  const [seleccionado, setSeleccionado] = useState<string | null>(null);

  const establecimientos = useQuery({
    queryKey: ["establecimientos"],
    queryFn: listarEstablecimientos,
  });
  const lista = establecimientos.data ?? [];

  useEffect(() => {
    if (!seleccionado && lista.length > 0) {
      setSeleccionado(lista[0].id);
    }
  }, [lista, seleccionado]);

  const actual = lista.find((item) => item.id === seleccionado) ?? null;

  const anios = useQuery({
    queryKey: ["anios", seleccionado],
    queryFn: () => listarAnios(seleccionado ?? ""),
    enabled: Boolean(seleccionado),
  });

  const [nombre, setNombre] = useState("");
  const [rut, setRut] = useState("");
  const crear = useMutation({
    mutationFn: crearEstablecimiento,
    onSuccess: async (nuevo) => {
      setNombre("");
      setRut("");
      setSeleccionado(nuevo.id);
      await consultas.invalidateQueries({ queryKey: ["establecimientos"] });
    },
  });

  const [anioNombre, setAnioNombre] = useState("");
  const [anioInicio, setAnioInicio] = useState("");
  const [anioFin, setAnioFin] = useState("");
  const nuevoAnio = useMutation({
    mutationFn: (datos: { nombre: string; fecha_inicio?: string; fecha_fin?: string }) =>
      crearAnio(seleccionado ?? "", datos),
    onSuccess: async () => {
      setAnioNombre("");
      setAnioInicio("");
      setAnioFin("");
      await consultas.invalidateQueries({ queryKey: ["anios", seleccionado] });
    },
  });

  const cambiarEstado = useMutation({
    mutationFn: (accion: { anioId: string; tipo: "activar" | "cerrar" }) =>
      accion.tipo === "activar"
        ? activarAnio(seleccionado ?? "", accion.anioId)
        : cerrarAnio(seleccionado ?? "", accion.anioId),
    onSuccess: async () => {
      await consultas.invalidateQueries({ queryKey: ["anios", seleccionado] });
    },
  });

  function alCrearEstablecimiento(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault();
    crear.mutate({ nombre, rut: rut.trim() ? rut : undefined });
  }

  function alCrearAnio(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault();
    nuevoAnio.mutate({
      nombre: anioNombre,
      fecha_inicio: anioInicio || undefined,
      fecha_fin: anioFin || undefined,
    });
  }

  return (
    <div className="pagina__pila">
      <header className="pagina__cabecera">
        <div>
          <h2>Establecimientos y año escolar</h2>
          <p>
            Un establecimiento tiene un solo año activo. Al cerrar un año queda en solo
            lectura y conserva su historial.
          </p>
        </div>
      </header>

      <div className="rejilla rejilla--dos">
        <section className="tarjeta">
          <h3>Establecimientos</h3>

          {establecimientos.isPending ? <p className="texto-tenue">Cargando…</p> : null}
          <Alerta error={establecimientos.error} />

          {lista.length === 0 && !establecimientos.isPending ? (
            <p className="texto-tenue">Todavía no hay establecimientos. Crea el primero.</p>
          ) : null}

          <ul className="lista-seleccion">
            {lista.map((item) => (
              <li key={item.id}>
                <button
                  type="button"
                  className={
                    item.id === seleccionado
                      ? "lista-seleccion__boton lista-seleccion__boton--activo"
                      : "lista-seleccion__boton"
                  }
                  onClick={() => setSeleccionado(item.id)}
                >
                  <span>{item.nombre}</span>
                  <small>{item.rut ?? "sin RUT"}</small>
                </button>
              </li>
            ))}
          </ul>

          <form className="formulario" onSubmit={alCrearEstablecimiento}>
            <label className="campo">
              <span>Nombre</span>
              <input
                value={nombre}
                onChange={(evento) => setNombre(evento.target.value)}
                placeholder="Liceo Bicentenario"
                required
                minLength={2}
              />
            </label>
            <label className="campo">
              <span>RUT (opcional)</span>
              <input
                value={rut}
                onChange={(evento) => setRut(evento.target.value)}
                placeholder="76.543.210-3"
              />
            </label>
            <Alerta error={crear.error} />
            <button
              type="submit"
              className="boton boton--primario"
              disabled={crear.isPending || nombre.trim().length < 2}
            >
              {crear.isPending ? "Creando…" : "Agregar establecimiento"}
            </button>
          </form>
        </section>

        <section className="tarjeta">
          <h3>{actual ? `Años de ${actual.nombre}` : "Años escolares"}</h3>

          {!actual ? (
            <p className="texto-tenue">Selecciona un establecimiento para ver sus años.</p>
          ) : (
            <>
              {anios.isPending ? <p className="texto-tenue">Cargando…</p> : null}
              <Alerta error={anios.error} />

              {anios.data && anios.data.length === 0 ? (
                <p className="texto-tenue">Sin años creados todavía.</p>
              ) : null}

              {anios.data && anios.data.length > 0 ? (
                <table className="tabla">
                  <thead>
                    <tr>
                      <th>Año</th>
                      <th>Estado</th>
                      <th>Inicio</th>
                      <th>Fin</th>
                      <th />
                    </tr>
                  </thead>
                  <tbody>
                    {anios.data.map((anio: AnioEscolar) => (
                      <tr key={anio.id}>
                        <td>{anio.nombre}</td>
                        <td>
                          <span className={`insignia insignia--${anio.estado.toLowerCase()}`}>
                            {ETIQUETA_ESTADO[anio.estado]}
                          </span>
                        </td>
                        <td>{fecha(anio.fecha_inicio)}</td>
                        <td>{fecha(anio.fecha_fin)}</td>
                        <td className="tabla__acciones">
                          {anio.estado === "PLANIFICACION" ? (
                            <button
                              type="button"
                              className="boton boton--mini"
                              disabled={cambiarEstado.isPending}
                              onClick={() =>
                                cambiarEstado.mutate({ anioId: anio.id, tipo: "activar" })
                              }
                            >
                              Activar
                            </button>
                          ) : null}
                          {anio.estado === "ACTIVO" ? (
                            <button
                              type="button"
                              className="boton boton--mini boton--secundario"
                              disabled={cambiarEstado.isPending}
                              onClick={() =>
                                cambiarEstado.mutate({ anioId: anio.id, tipo: "cerrar" })
                              }
                            >
                              Cerrar
                            </button>
                          ) : null}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              ) : null}

              <Alerta error={cambiarEstado.error} />

              <form className="formulario formulario--fila" onSubmit={alCrearAnio}>
                <label className="campo">
                  <span>Año</span>
                  <input
                    value={anioNombre}
                    onChange={(evento) => setAnioNombre(evento.target.value)}
                    placeholder="2026"
                    required
                    minLength={4}
                  />
                </label>
                <label className="campo">
                  <span>Inicio</span>
                  <input
                    type="date"
                    value={anioInicio}
                    onChange={(evento) => setAnioInicio(evento.target.value)}
                  />
                </label>
                <label className="campo">
                  <span>Fin</span>
                  <input
                    type="date"
                    value={anioFin}
                    onChange={(evento) => setAnioFin(evento.target.value)}
                  />
                </label>
                <button
                  type="submit"
                  className="boton boton--primario"
                  disabled={nuevoAnio.isPending || anioNombre.trim().length < 4}
                >
                  {nuevoAnio.isPending ? "Creando…" : "Agregar año"}
                </button>
              </form>
              <Alerta error={nuevoAnio.error} />
            </>
          )}
        </section>
      </div>
    </div>
  );
}
