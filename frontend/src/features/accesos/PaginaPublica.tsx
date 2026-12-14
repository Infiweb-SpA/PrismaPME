import { useMutation, useQuery } from "@tanstack/react-query";
import { useState, type FormEvent } from "react";
import { Link, useParams } from "react-router-dom";

import { ErrorApi } from "../../shared/api/cliente";
import {
  obtenerActividad,
  registrarFirma,
  type FirmaRegistrada,
  type TipoAcceso,
} from "./api";

const ETIQUETA_TIPO: Record<TipoAcceso, string> = {
  SALIDA: "Salida pedagógica",
  REUNION: "Reunión",
  ENTREVISTA: "Entrevista",
};

function mensajeDeError(error: unknown): string {
  if (error instanceof ErrorApi) {
    return error.detalle || error.message;
  }
  return error instanceof Error ? error.message : "No se pudo completar la operación.";
}

export function PaginaPublica() {
  const { token = "" } = useParams();
  const actividad = useQuery({
    queryKey: ["publico", token],
    queryFn: () => obtenerActividad(token),
    retry: false,
  });

  const [run, setRun] = useState("");
  const [nombre, setNombre] = useState("");
  const [comprobante, setComprobante] = useState<FirmaRegistrada | null>(null);

  const firmar = useMutation({
    mutationFn: () => registrarFirma(token, { run, nombre }),
    onSuccess: (firma) => setComprobante(firma),
  });

  function alEnviar(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault();
    firmar.mutate();
  }

  if (actividad.isPending) {
    return (
      <main className="publico">
        <section className="publico__tarjeta">
          <p className="texto-tenue">Cargando actividad…</p>
        </section>
      </main>
    );
  }

  if (actividad.isError) {
    return (
      <main className="publico">
        <section className="publico__tarjeta">
          <h1>Enlace no disponible</h1>
          <p className="alerta alerta--error" role="alert">
            {mensajeDeError(actividad.error)}
          </p>
          <p className="texto-tenue">
            Pide al responsable de la actividad que genere un enlace nuevo.
          </p>
        </section>
      </main>
    );
  }

  return (
    <main className="publico">
      <section className="publico__tarjeta">
        <header className="publico__cabecera">
          <h1>{actividad.data.titulo}</h1>
          <p className="texto-tenue">
            {ETIQUETA_TIPO[actividad.data.tipo]} · {actividad.data.establecimiento}
          </p>
        </header>

        {comprobante ? (
          <div className="publico__gracias" role="status">
            <h2>Registro completado</h2>
            <p>Tu asistencia quedó registrada. Puedes cerrar esta página.</p>

            <dl className="comprobante">
              <div className="comprobante__fila">
                <dt>Comprobante</dt>
                <dd>
                  <code>{comprobante.evidencia.id}</code>
                </dd>
              </div>
              <div className="comprobante__fila">
                <dt>Huella SHA-256</dt>
                <dd>
                  <code className="comprobante__hash">
                    {comprobante.evidencia.hash_sha256}
                  </code>
                </dd>
              </div>
              <div className="comprobante__fila">
                <dt>Hora de la firma</dt>
                <dd>
                  {new Date(comprobante.evidencia.firmado_en).toLocaleString("es-CL")}
                </dd>
              </div>
            </dl>

            <p className="texto-tenue">
              Guarda estos datos como comprobante de tu firma.
            </p>
            <Link
              className="boton boton--secundario"
              to={`/v/${comprobante.evidencia.id}`}
            >
              Ver este comprobante
            </Link>
          </div>
        ) : (
          <form className="formulario" onSubmit={alEnviar}>
            <p className="alerta alerta--info">{actividad.data.alcance_firma}</p>

            <label className="campo">
              <span>RUN</span>
              <input
                value={run}
                onChange={(evento) => setRun(evento.target.value)}
                placeholder="12.345.678-5"
                required
                inputMode="text"
              />
            </label>
            <label className="campo">
              <span>Nombre completo</span>
              <input
                value={nombre}
                onChange={(evento) => setNombre(evento.target.value)}
                placeholder="Ana Pérez"
                required
                minLength={3}
              />
            </label>

            {firmar.isError ? (
              <p className="alerta alerta--error" role="alert">
                {mensajeDeError(firmar.error)}
              </p>
            ) : null}

            <button
              type="submit"
              className="boton boton--primario"
              disabled={firmar.isPending}
            >
              {firmar.isPending ? "Registrando…" : "Firmar asistencia"}
            </button>
          </form>
        )}

        <p className="texto-tenue publico__pie">
          Vence a las{" "}
          {new Date(actividad.data.expira_en).toLocaleTimeString("es-CL", {
            hour: "2-digit",
            minute: "2-digit",
          })}
          .
        </p>
      </section>
    </main>
  );
}
