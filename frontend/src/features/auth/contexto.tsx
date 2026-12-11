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
  guardarTokens,
  haySesion,
  limpiarTokens,
  pedir,
  tokenDeRefresco,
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
  refresh_token: string;
  usuario: Usuario;
};

const Contexto = createContext<EstadoSesion | null>(null);

export function ProveedorSesion({ children }: { children: ReactNode }) {
  const [usuario, setUsuario] = useState<Usuario | null>(null);
  const [cargando, setCargando] = useState(true);

  // Al recargar la página se recupera la sesión desde el token guardado.
  useEffect(() => {
    let activo = true;

    async function recuperar() {
      if (!haySesion()) {
        setCargando(false);
        return;
      }
      try {
        const datos = await pedir<Usuario>("/api/auth/yo");
        if (activo) {
          setUsuario(datos);
        }
      } catch {
        limpiarTokens();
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

    guardarTokens(datos.access_token, datos.refresh_token);
    setUsuario(datos.usuario);
  }, []);

  const salir = useCallback(async () => {
    const refresco = tokenDeRefresco();
    if (refresco) {
      try {
        await pedir<void>("/api/auth/logout", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ refresh_token: refresco }),
        });
      } catch {
        // Si el servidor no responde, la sesión local se cierra igual.
      }
    }
    limpiarTokens();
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
