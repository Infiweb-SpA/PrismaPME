import {
  createContext,
  useCallback,
  useContext,
  useMemo,
  useState,
  type ReactNode,
} from "react";

export type Usuario = {
  nombre: string;
  correo: string;
  rol: string;
};

type EstadoSesion = {
  usuario: Usuario | null;
  entrar: (correo: string, clave: string) => Promise<void>;
  salir: () => void;
};

/**
 * Sesión simulada.
 *
 * MOCK: no hay backend de autenticación todavía. Este archivo se reemplaza en
 * F1.2 por el cliente real (JWT corto + refresh revocable, ADR-004). Mientras
 * tanto la clave es literalmente "demo" y la sesión vive en localStorage.
 */
const CLAVE_ALMACEN = "prismapme.sesion";
const CLAVE_DEMO = "demo";

const Contexto = createContext<EstadoSesion | null>(null);

function leerSesionGuardada(): Usuario | null {
  try {
    const crudo = localStorage.getItem(CLAVE_ALMACEN);
    return crudo ? (JSON.parse(crudo) as Usuario) : null;
  } catch {
    return null;
  }
}

export function ProveedorSesion({ children }: { children: ReactNode }) {
  const [usuario, setUsuario] = useState<Usuario | null>(leerSesionGuardada);

  const entrar = useCallback(async (correo: string, clave: string) => {
    await new Promise((resolver) => setTimeout(resolver, 250));

    if (!correo.includes("@") || correo.length < 5) {
      throw new Error("Ingresa un correo válido.");
    }
    if (clave !== CLAVE_DEMO) {
      throw new Error('Credenciales inválidas. La clave de demostración es "demo".');
    }

    const nuevo: Usuario = {
      nombre: correo.split("@")[0] ?? correo,
      correo,
      rol: "Administrador",
    };
    localStorage.setItem(CLAVE_ALMACEN, JSON.stringify(nuevo));
    setUsuario(nuevo);
  }, []);

  const salir = useCallback(() => {
    localStorage.removeItem(CLAVE_ALMACEN);
    setUsuario(null);
  }, []);

  const valor = useMemo<EstadoSesion>(
    () => ({ usuario, entrar, salir }),
    [usuario, entrar, salir],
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
