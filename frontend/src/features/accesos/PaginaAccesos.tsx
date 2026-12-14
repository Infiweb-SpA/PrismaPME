import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import QRCode from "qrcode";
import { useEffect, useState, type FormEvent } from "react";

import { ErrorApi } from "../../shared/api/cliente";
import { useEstablecimiento } from "../nucleo/contextoEstablecimiento";
import {
  cerrarAcceso,
  crearAcceso,
  listarAccesos,
  listarRegistros,
  type AccesoCreado,
  type Sesion,
  type TipoAcceso,
} from "./api";

const ETIQUETA_TIPO: Record<TipoAcceso, string> = {
  SALIDA: "Salida pedagógica",
  REUNION: "Reunión",
  ENTREVISTA: "Entrevista",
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

function CodigoQr({ texto }: { texto: string }) {
  const [imagen, setImagen] = useState<string | null>(null);

  useEffect(() => {
    let activo = true;
    QRCode.toDataURL(texto, { margin: 1, width: 220 })
      .then((url) => {
        if (activo) {
          setImagen(url);
        }
      })
      .catch(() => {
        if (activo) {
          setImagen(null);
        }
      });
    return () => {
      activo = false;
    };
  }, [texto]);

  return imagen ? (
    <img className="qr" src={imagen} alt="Código QR del enlace" />
  ) : (
    <p className="texto-tenue">No se pudo generar el QR. Comparte el enlace.</p>
  );
}

function estadoDe(sesion: Sesion): { texto: string; clase: string } {
  if (sesion.cerrada_en) {
    return { texto: "Cerrada", clase: "insignia--cerrado" };
  }
  if (new Date(sesion.expira_en) <= new Date()) {
    return { texto: "Vencida", clase: "insignia--cerrado" };
  }
  return { texto: "Abierta", clase: "insignia--activo" };
}

export function PaginaAccesos() {
  const consultas = useQueryClient();
  const { seleccionado } = useEstablecimiento();

  const [tipo, setTipo] = useState<TipoAcceso>("SALIDA");
  const [titulo, setTitulo] = useState("");
  const [minutos, setMinutos] = useState(30);
  const [creado, setCreado] = useState<AccesoCreado | null>(null);
  const [seleccionId, setSeleccionId] = useState<string | null>(null);

  const sesiones = useQuery({
    queryKey: ["accesos", seleccionado?.id],
    queryFn: () => listarAccesos(seleccionado?.id ?? ""),
    enabled: Boolean(seleccionado),
  });

  const registros = useQuery({
    queryKey: ["registros", seleccionado?.id, seleccionId],
    queryFn: () => listarRegistros(seleccionado?.id ?? "", seleccionId ?? ""),
    enabled: Boolean(seleccionado && seleccionId),
  });

  const crear = useMutation({
    mutationFn: (datos: { tipo: TipoAcceso; titulo: string; minutos_vigencia: number }) =>
      crearAcceso(seleccionado?.id ?? "", datos),
    onSuccess: async (nuevo) => {
      setCreado(nuevo);
      setTitulo("");
      setSeleccionId(nuevo.id);
      await consultas.invalidateQueries({ queryKey: ["accesos", seleccionado?.id] });
    },
  });

  const cerrar = useMutation({
    mutationFn: (sesionId: string) => cerrarAcceso(seleccionado?.id ?? "", sesionId),
    onSuccess: async () => {
      await consultas.invalidateQueries({ queryKey: ["accesos", seleccionado?.id] });
    },
  });

  function alCrear(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault();
    crear.mutate({ tipo, titulo, minutos_vigencia: minutos });
  }

  const enlace = creado ? `${window.location.origin}/p/${creado.token}` : "";

  return (
    <div className="pagina__pila">
      <header className="pagina__cabecera">
        <div>
          <h2>Accesos públicos</h2>
          <p>
            Un enlace por actividad, reutilizable por muchas personas. Vence a la hora
            indicada y también se puede cerrar antes.
          </p>
        </div>
      </header>

      <div className="rejilla rejilla--dos">
        <section className="tarjeta">
          <h3>Nuevo enlace</h3>

          {!seleccionado ? (
            <p className="texto-tenue">Selecciona un establecimiento en la cabecera.</p>
          ) : (
            <form className="formulario" onSubmit={alCrear}>
              <label className="campo">
                <span>Tipo de actividad</span>
                <select
                  value={tipo}
                  onChange={(evento) => setTipo(evento.target.value as TipoAcceso)}
                >
                  <option value="SALIDA">Salida pedagógica</option>
                  <option value="REUNION">Reunión de plan local</option>
                  <option value="ENTREVISTA">Entrevista con apoderado</option>
                </select>
              </label>
              <label className="campo">
                <span>Título</span>
                <input
                  value={titulo}
                  onChange={(evento) => setTitulo(evento.target.value)}
                  placeholder="Salida al Museo de Historia Natural"
                  required
                  minLength={3}
                />
              </label>
              <label className="campo">
                <span>Vigencia (minutos)</span>
                <input
                  type="number"
                  min={1}
                  max={480}
                  value={minutos}
                  onChange={(evento) => setMinutos(Number(evento.target.value))}
                />
              </label>
              <Alerta error={crear.error} />
              <button
                type="submit"
                className="boton boton--primario"
                disabled={crear.isPending || titulo.trim().length < 3}
              >
                {crear.isPending ? "Creando…" : "Crear enlace"}
              </button>
            </form>
          )}

          {creado ? (
            <div className="enlace">
              <p className="texto-tenue">
                Comparte este enlace ahora. El token no se puede volver a ver.
              </p>
              <CodigoQr texto={enlace} />
              <code className="enlace__texto">{enlace}</code>
              <button
                type="button"
                className="boton boton--secundario"
                onClick={() => {
                  void navigator.clipboard?.writeText(enlace);
                }}
              >
                Copiar enlace
              </button>
            </div>
          ) : null}
        </section>

        <section className="tarjeta">
          <h3>Actividades</h3>
          {sesiones.isPending ? <p className="texto-tenue">Cargando…</p> : null}
          <Alerta error={sesiones.error} />

          {sesiones.data && sesiones.data.length === 0 ? (
            <p className="texto-tenue">Todavía no hay enlaces creados.</p>
          ) : null}

          {sesiones.data && sesiones.data.length > 0 ? (
            <table className="tabla">
              <thead>
                <tr>
                  <th>Título</th>
                  <th>Tipo</th>
                  <th>Estado</th>
                  <th />
                </tr>
              </thead>
              <tbody>
                {sesiones.data.map((sesion) => {
                  const estado = estadoDe(sesion);
                  return (
                    <tr key={sesion.id}>
                      <td>{sesion.titulo}</td>
                      <td>{ETIQUETA_TIPO[sesion.tipo]}</td>
                      <td>
                        <span className={`insignia ${estado.clase}`}>
                          {estado.texto}
                        </span>
                      </td>
                      <td className="tabla__acciones">
                        <button
                          type="button"
                          className="boton boton--mini boton--secundario"
                          onClick={() => setSeleccionId(sesion.id)}
                        >
                          Registros
                        </button>
                        {!sesion.cerrada_en ? (
                          <button
                            type="button"
                            className="boton boton--mini"
                            disabled={cerrar.isPending}
                            onClick={() => cerrar.mutate(sesion.id)}
                          >
                            Cerrar
                          </button>
                        ) : null}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          ) : null}

          <Alerta error={cerrar.error} />

          {seleccionId ? (
            <div className="registros">
              <h4>Registros</h4>
              <Alerta error={registros.error} />
              {registros.data && registros.data.length === 0 ? (
                <p className="texto-tenue">Sin registros todavía.</p>
              ) : null}
              {registros.data && registros.data.length > 0 ? (
                <>
                  <table className="tabla">
                    <thead>
                      <tr>
                        <th>RUN</th>
                        <th>Nombre</th>
                        <th>Hora</th>
                        <th>Evidencia</th>
                      </tr>
                    </thead>
                    <tbody>
                      {registros.data.map((registro) => {
                        const evidencia = registro.evidencia;
                        return (
                          <tr key={registro.id}>
                            <td>{registro.run}</td>
                            <td>{registro.nombre}</td>
                            <td>
                              {new Date(registro.creado_en).toLocaleTimeString(
                                "es-CL",
                              )}
                            </td>
                            <td>
                              {evidencia ? (
                                <span className="tabla__evidencia">
                                  <span
                                    className={`insignia ${
                                      evidencia.integra
                                        ? "insignia--activo"
                                        : "insignia--cerrado"
                                    }`}
                                  >
                                    {evidencia.integra ? "Íntegra" : "Alterada"}
                                  </span>
                                  <code title={evidencia.hash_sha256}>
                                    {evidencia.hash_sha256.slice(0, 12)}…
                                  </code>
                                  <button
                                    type="button"
                                    className="boton boton--mini boton--fantasma"
                                    onClick={() => {
                                      void navigator.clipboard?.writeText(
                                        evidencia.hash_sha256,
                                      );
                                    }}
                                  >
                                    Copiar huella
                                  </button>
                                </span>
                              ) : (
                                <span className="texto-tenue">—</span>
                              )}
                            </td>
                          </tr>
                        );
                      })}
                    </tbody>
                  </table>
                  <p className="texto-tenue">
                    Cada firma guarda una huella SHA-256. «Alterada» significa que
                    los datos cambiaron y la huella ya no coincide.
                  </p>
                </>
              ) : null}
            </div>
          ) : null}
        </section>
      </div>
    </div>
  );
}
