import { useQuery } from "@tanstack/react-query";
import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from "react";

import { listarEstablecimientos, type Establecimiento } from "./api";

const CLAVE_ALMACEN = "prismapme.establecimiento";

type Estado = {
  establecimientos: Establecimiento[];
  seleccionado: Establecimiento | null;
  seleccionar: (id: string) => void;
  cargando: boolean;
};

const Contexto = createContext<Estado | null>(null);

/**
 * Establecimiento activo de la sesión.
 *
 * Vive dentro del área protegida: la consulta exige token. Si el usuario no
 * tiene establecimientos, `seleccionado` queda en `null` y las pantallas que lo
 * necesiten muestran un aviso en vez de romperse.
 */
export function ProveedorEstablecimiento({ children }: { children: ReactNode }) {
  const [seleccionadoId, setSeleccionadoId] = useState<string | null>(() =>
    localStorage.getItem(CLAVE_ALMACEN),
  );

  const consulta = useQuery({
    queryKey: ["establecimientos"],
    queryFn: listarEstablecimientos,
  });
  const establecimientos = consulta.data ?? [];

  useEffect(() => {
    if (establecimientos.length === 0) {
      return;
    }
    const sigueExistiendo = establecimientos.some(
      (item) => item.id === seleccionadoId,
    );
    if (!sigueExistiendo) {
      setSeleccionadoId(establecimientos[0].id);
    }
  }, [establecimientos, seleccionadoId]);

  const seleccionar = useCallback((id: string) => {
    setSeleccionadoId(id);
    localStorage.setItem(CLAVE_ALMACEN, id);
  }, []);

  const valor = useMemo<Estado>(() => {
    const seleccionado =
      establecimientos.find((item) => item.id === seleccionadoId) ?? null;
    return {
      establecimientos,
      seleccionado,
      seleccionar,
      cargando: consulta.isPending,
    };
  }, [establecimientos, seleccionadoId, seleccionar, consulta.isPending]);

  return <Contexto.Provider value={valor}>{children}</Contexto.Provider>;
}

export function useEstablecimiento(): Estado {
  const contexto = useContext(Contexto);
  if (!contexto) {
    throw new Error(
      "useEstablecimiento debe usarse dentro de ProveedorEstablecimiento",
    );
  }
  return contexto;
}
