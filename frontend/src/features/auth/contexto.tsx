import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from "react";

import {
  guardarAccess,
  olvidarSesion,
  pedir,
  renovarSesion,
} from "../../shared/api/cliente";

export type Usuario = {
  id: string;
  nombre: string;
  correo: string;
};

type EstadoSesion = {
  usuario: Usuario | null;
  cargando: boolean;
  entrar: (correo: string, clave: string) => Promise<void>;
  salir: () => Promise<void>;
};

type RespuestaLogin = {
  access_token: string;
  usuario: Usuario;
};

const Contexto = createContext<EstadoSesion | null>(null);

export function ProveedorSesion({ children }: { children: ReactNode }) {
  const [usuario, setUsuario] = useState<Usuario | null>(null);
  const [cargando, setCargando] = useState(true);

  // Al recargar, el access token se perdió (vive en memoria) pero la cookie
  // HttpOnly sigue ahí: se pide uno nuevo y, si sirve, se recupera el usuario.
  useEffect(() => {
    let activo = true;

    async function recuperar() {
      try {
        if (!(await renovarSesion())) {
          return;
        }
        const datos = await pedir<Usuario>("/api/auth/yo");
        if (activo) {
          setUsuario(datos);
        }
      } catch {
        olvidarSesion();
      } finally {
        if (activo) {
          setCargando(false);
        }
      }
    }

    void recuperar();
    return () => {
      activo = false;
    };
  }, []);

  const entrar = useCallback(async (correo: string, clave: string) => {
    if (!correo.includes("@")) {
      throw new Error("Ingresa un correo válido.");
    }

    const datos = await pedir<RespuestaLogin>("/api/auth/login", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ correo, clave }),
    });

    guardarAccess(datos.access_token);
    setUsuario(datos.usuario);
  }, []);

  const salir = useCallback(async () => {
    try {
      // El refresh va en la cookie HttpOnly y el access en la cabecera: el
      // backend revoca ambos.
      await pedir<void>("/api/auth/logout", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: "{}",
      });
    } catch {
      // Si el servidor no responde, la sesión local se cierra igual.
    }
    olvidarSesion();
    setUsuario(null);
  }, []);

  const valor = useMemo<EstadoSesion>(
    () => ({ usuario, cargando, entrar, salir }),
    [usuario, cargando, entrar, salir],
  );

  return <Contexto.Provider value={valor}>{children}</Contexto.Provider>;
}

export function useSesion(): EstadoSesion {
  const contexto = useContext(Contexto);
  if (!contexto) {
    throw new Error("useSesion debe usarse dentro de ProveedorSesion");
  }
  return contexto;
}
