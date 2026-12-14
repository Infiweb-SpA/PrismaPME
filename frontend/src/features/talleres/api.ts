import { pedir } from "../../shared/api/cliente";

export type TipoTaller = "TALLER" | "SALIDA";

export type Taller = {
  id: string;
  anio_escolar_id: string;
  accion_pme_id: string;
  codigo_estandar: string;
  tipo: TipoTaller;
  nombre: string;
  descripcion: string;
  fecha_inicio: string | null;
  fecha_fin: string | null;
  lugar: string;
  responsable: string;
  creado_en: string;
};

export type TallerDatos = {
  anio_escolar_id: string;
  accion_pme_id: string;
  tipo: TipoTaller;
  nombre: string;
  descripcion: string;
  fecha_inicio: string | null;
  fecha_fin: string | null;
  lugar: string;
  responsable: string;
};

export function listarTalleres(
  establecimientoId: string,
  anioEscolarId: string,
): Promise<Taller[]> {
  return pedir<Taller[]>(
    `/api/establecimientos/${establecimientoId}/talleres?anio_escolar_id=${encodeURIComponent(anioEscolarId)}`,
  );
}

export function crearTaller(
  establecimientoId: string,
  datos: TallerDatos,
): Promise<Taller> {
  return pedir<Taller>(`/api/establecimientos/${establecimientoId}/talleres`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(datos),
  });
}

export function actualizarTaller(
  establecimientoId: string,
  tallerId: string,
  datos: Partial<Omit<TallerDatos, "anio_escolar_id">>,
): Promise<Taller> {
  return pedir<Taller>(
    `/api/establecimientos/${establecimientoId}/talleres/${tallerId}`,
    {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(datos),
    },
  );
}

export function eliminarTaller(
  establecimientoId: string,
  tallerId: string,
): Promise<void> {
  return pedir<void>(
    `/api/establecimientos/${establecimientoId}/talleres/${tallerId}`,
    { method: "DELETE" },
  );
}
