import { useState, type FormEvent } from "react";
import { useNavigate } from "react-router-dom";

import { ErrorApi } from "../../shared/api/cliente";
import { useSesion } from "./contexto";

export function PaginaLogin() {
  const { entrar } = useSesion();
  const navegar = useNavigate();

  const [correo, setCorreo] = useState("");
  const [clave, setClave] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [enviando, setEnviando] = useState(false);

  async function alEnviar(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault();
    setError(null);
    setEnviando(true);
    try {
      await entrar(correo.trim(), clave);
      navegar("/", { replace: true });
    } catch (causa) {
      if (causa instanceof ErrorApi) {
        setError(causa.detalle || causa.message);
      } else if (causa instanceof Error) {
        setError(causa.message);
      } else {
        setError("No se pudo iniciar sesión.");
      }
    } finally {
      setEnviando(false);
    }
  }

  return (
    <main className="login">
      <section className="login__tarjeta">
        <header className="login__marca">
          <span className="login__logo" aria-hidden="true">
            P
          </span>
          <div>
            <h1>PrismaPME</h1>
            <p>Gestión PME y acompañamiento escolar</p>
          </div>
        </header>

        <form className="login__formulario" onSubmit={alEnviar} noValidate>
          <label className="campo">
            <span>Correo institucional</span>
            <input
              type="email"
              name="correo"
              autoComplete="username"
              placeholder="director@liceo.cl"
              value={correo}
              onChange={(evento) => setCorreo(evento.target.value)}
              required
            />
          </label>

          <label className="campo">
            <span>Contraseña</span>
            <input
              type="password"
              name="clave"
              autoComplete="current-password"
              placeholder="••••••••"
              value={clave}
              onChange={(evento) => setClave(evento.target.value)}
              required
            />
          </label>

          {error ? (
            <p className="alerta alerta--error" role="alert">
              {error}
            </p>
          ) : null}

          <button type="submit" className="boton boton--primario" disabled={enviando}>
            {enviando ? "Ingresando…" : "Ingresar"}
          </button>
        </form>

        <p className="login__pista">
          Usuario de demostración: <code>director@liceo.cl</code> · clave{" "}
          <code>demo1234</code>
        </p>
      </section>
    </main>
  );
}
