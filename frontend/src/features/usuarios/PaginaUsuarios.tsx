import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState, type FormEvent } from "react";

import { ErrorApi } from "../../shared/api/cliente";
import { useEstablecimiento } from "../nucleo/contextoEstablecimiento";
import {
  ROLES,
  asignarRol,
  cambiarActivo,
  crearUsuario,
  listarAsignaciones,
  listarUsuarios,
  revocarRol,
  type Rol,
  type Usuario,
} from "./api";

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

export function PaginaUsuarios() {
  const consultas = useQueryClient();
  const { seleccionado } = useEstablecimiento();

  const usuarios = useQuery({ queryKey: ["usuarios"], queryFn: listarUsuarios });
  const asignaciones = useQuery({
    queryKey: ["asignaciones", seleccionado?.id],
    queryFn: () => listarAsignaciones(seleccionado?.id ?? ""),
    enabled: Boolean(seleccionado),
  });

  const [nombre, setNombre] = useState("");
  const [correo, setCorreo] = useState("");
  const [clave, setClave] = useState("");
  const [asignado, setAsignado] = useState<string>("");
  const [rol, setRol] = useState<Rol>("DOCENTE");

  const crear = useMutation({
    mutationFn: crearUsuario,
    onSuccess: async () => {
      setNombre("");
      setCorreo("");
      setClave("");
      await consultas.invalidateQueries({ queryKey: ["usuarios"] });
    },
  });

  const alternar = useMutation({
    mutationFn: (datos: { usuarioId: string; activo: boolean }) =>
      cambiarActivo(datos.usuarioId, datos.activo),
    onSuccess: async () => {
      await consultas.invalidateQueries({ queryKey: ["usuarios"] });
    },
  });

  const asignar = useMutation({
    mutationFn: (datos: { usuarioId: string; rol: Rol }) =>
      asignarRol(seleccionado?.id ?? "", datos.usuarioId, datos.rol),
    onSuccess: async () => {
      await consultas.invalidateQueries({
        queryKey: ["asignaciones", seleccionado?.id],
      });
    },
  });

  const revocar = useMutation({
    mutationFn: (datos: { usuarioId: string; rol: Rol }) =>
      revocarRol(seleccionado?.id ?? "", datos.usuarioId, datos.rol),
    onSuccess: async () => {
      await consultas.invalidateQueries({
        queryKey: ["asignaciones", seleccionado?.id],
      });
    },
  });

  function alCrear(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault();
    crear.mutate({ nombre, correo, clave });
  }

  function alAsignar(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault();
    if (!asignado) {
      return;
    }
    asignar.mutate({ usuarioId: asignado, rol });
  }

  const lista = usuarios.data ?? [];

  return (
    <div className="pagina__pila">
      <header className="pagina__cabecera">
        <div>
          <h2>Usuarios</h2>
          <p>
            El alta de usuarios es global; los roles se asignan por establecimiento.
          </p>
        </div>
      </header>

      <div className="rejilla rejilla--dos">
        <section className="tarjeta">
          <h3>Cuentas</h3>

          {usuarios.isPending ? <p className="texto-tenue">Cargando…</p> : null}
          <Alerta error={usuarios.error} />

          {lista.length > 0 ? (
            <table className="tabla">
              <thead>
                <tr>
                  <th>Nombre</th>
                  <th>Correo</th>
                  <th>Estado</th>
                  <th />
                </tr>
              </thead>
              <tbody>
                {lista.map((usuario: Usuario) => (
                  <tr key={usuario.id}>
                    <td>{usuario.nombre}</td>
                    <td>{usuario.correo}</td>
                    <td>
                      <span
                        className={
                          usuario.activo
                            ? "insignia insignia--activo"
                            : "insignia insignia--cerrado"
                        }
                      >
                        {usuario.activo ? "Activa" : "Inactiva"}
                      </span>
                    </td>
                    <td className="tabla__acciones">
                      <button
                        type="button"
                        className="boton boton--mini boton--secundario"
                        disabled={alternar.isPending}
                        onClick={() =>
                          alternar.mutate({
                            usuarioId: usuario.id,
                            activo: !usuario.activo,
                          })
                        }
                      >
                        {usuario.activo ? "Desactivar" : "Activar"}
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          ) : null}

          <Alerta error={alternar.error} />

          <form className="formulario" onSubmit={alCrear}>
            <label className="campo">
              <span>Nombre</span>
              <input
                value={nombre}
                onChange={(evento) => setNombre(evento.target.value)}
                placeholder="María Docente"
                required
                minLength={2}
              />
            </label>
            <label className="campo">
              <span>Correo</span>
              <input
                type="email"
                value={correo}
                onChange={(evento) => setCorreo(evento.target.value)}
                placeholder="docente@liceo.cl"
                required
              />
            </label>
            <label className="campo">
              <span>Clave inicial</span>
              <input
                type="password"
                value={clave}
                onChange={(evento) => setClave(evento.target.value)}
                placeholder="mínimo 8 caracteres"
                required
                minLength={8}
              />
            </label>
            <Alerta error={crear.error} />
            <button
              type="submit"
              className="boton boton--primario"
              disabled={crear.isPending || nombre.trim().length < 2}
            >
              {crear.isPending ? "Creando…" : "Crear usuario"}
            </button>
          </form>
        </section>

        <section className="tarjeta">
          <h3>
            Roles en {seleccionado ? seleccionado.nombre : "el establecimiento"}
          </h3>

          {!seleccionado ? (
            <p className="texto-tenue">
              No hay establecimiento seleccionado. Créalo o pide acceso a uno.
            </p>
          ) : (
            <>
              {asignaciones.isPending ? (
                <p className="texto-tenue">Cargando…</p>
              ) : null}
              <Alerta error={asignaciones.error} />

              {asignaciones.data && asignaciones.data.length === 0 ? (
                <p className="texto-tenue">Todavía no hay roles asignados aquí.</p>
              ) : null}

              {asignaciones.data && asignaciones.data.length > 0 ? (
                <table className="tabla">
                  <thead>
                    <tr>
                      <th>Usuario</th>
                      <th>Rol</th>
                      <th />
                    </tr>
                  </thead>
                  <tbody>
                    {asignaciones.data.map((fila) => (
                      <tr key={`${fila.usuario_id}-${fila.rol}`}>
                        <td>{fila.correo}</td>
                        <td>{fila.rol}</td>
                        <td className="tabla__acciones">
                          <button
                            type="button"
                            className="boton boton--mini boton--secundario"
                            disabled={revocar.isPending}
                            onClick={() =>
                              revocar.mutate({
                                usuarioId: fila.usuario_id,
                                rol: fila.rol,
                              })
                            }
                          >
                            Revocar
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              ) : null}

              <Alerta error={revocar.error} />

              <form className="formulario" onSubmit={alAsignar}>
                <label className="campo">
                  <span>Usuario</span>
                  <select
                    value={asignado}
                    onChange={(evento) => setAsignado(evento.target.value)}
                    required
                  >
                    <option value="">Selecciona un usuario</option>
                    {lista.map((usuario) => (
                      <option key={usuario.id} value={usuario.id}>
                        {usuario.correo}
                      </option>
                    ))}
                  </select>
                </label>
                <label className="campo">
                  <span>Rol</span>
                  <select
                    value={rol}
                    onChange={(evento) => setRol(evento.target.value as Rol)}
                  >
                    {ROLES.map((nombreRol) => (
                      <option key={nombreRol} value={nombreRol}>
                        {nombreRol}
                      </option>
                    ))}
                  </select>
                </label>
                <Alerta error={asignar.error} />
                <button
                  type="submit"
                  className="boton boton--primario"
                  disabled={asignar.isPending || !asignado}
                >
                  {asignar.isPending ? "Asignando…" : "Asignar rol"}
                </button>
              </form>
            </>
          )}
        </section>
      </div>
    </div>
  );
}
