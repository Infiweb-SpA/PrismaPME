import { useQuery } from "@tanstack/react-query";
import { useParams } from "react-router-dom";

import { ErrorApi } from "../../shared/api/cliente";
import { obtenerComprobante, type TipoAcceso } from "./api";

const ETIQUETA_TIPO: Record<TipoAcceso, string> = {
  SALIDA: "Salida pedagógica",
  REUNION: "Reunión",
  ENTREVISTA: "Entrevista",
};

function mensajeDeError(error: unknown): string {
  if (error instanceof ErrorApi) {
    return error.detalle || error.message;
  }
  return error instanceof Error ? error.message : "No se pudo verificar el comprobante.";
}

export function PaginaVerificacion() {
  const { evidenciaId = "" } = useParams();
  const comprobante = useQuery({
    queryKey: ["comprobante", evidenciaId],
    queryFn: () => obtenerComprobante(evidenciaId),
    retry: false,
  });

  if (comprobante.isPending) {
    return (
      <main className="publico">
        <section className="publico__tarjeta">
          <p className="texto-tenue">Verificando comprobante…</p>
        </section>
      </main>
    );
  }

  if (comprobante.isError) {
    return (
      <main className="publico">
        <section className="publico__tarjeta">
          <h1>Comprobante no disponible</h1>
          <p className="alerta alerta--error" role="alert">
            {mensajeDeError(comprobante.error)}
          </p>
          <p className="texto-tenue">
            Revisa que el enlace esté completo. El comprobante se abre con su
            identificador, no con el RUN.
          </p>
        </section>
      </main>
    );
  }

  const datos = comprobante.data;

  return (
    <main className="publico">
      <section className="publico__tarjeta">
        <header className="publico__cabecera">
          <h1>Comprobante de firma</h1>
          <p className="texto-tenue">
            {ETIQUETA_TIPO[datos.tipo]} · {datos.establecimiento}
          </p>
        </header>

        <p>
          <span
            className={`insignia ${datos.integra ? "insignia--activo" : "insignia--cerrado"}`}
          >
            {datos.integra ? "Íntegra" : "Alterada"}
          </span>
        </p>

        <dl className="comprobante">
          <div className="comprobante__fila">
            <dt>Actividad</dt>
            <dd>{datos.titulo}</dd>
          </div>
          <div className="comprobante__fila">
            <dt>RUN del firmante</dt>
            <dd>{datos.run}</dd>
          </div>
          <div className="comprobante__fila">
            <dt>Hora de la firma</dt>
            <dd>{new Date(datos.firmado_en).toLocaleString("es-CL")}</dd>
          </div>
          <div className="comprobante__fila">
            <dt>Huella SHA-256</dt>
            <dd>
              <code className="comprobante__hash">{datos.hash_sha256}</code>
            </dd>
          </div>
        </dl>

        <p className="texto-tenue">
          {datos.integra
            ? "La huella se recalcula en cada consulta y coincide con la guardada."
            : "Los datos cambiaron desde la firma: la huella ya no coincide."}{" "}
          Esta firma es evidencia interna, no una firma electrónica avanzada.
        </p>
      </section>
    </main>
  );
}
