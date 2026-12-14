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

export type TipoInstrumento = "CHECKLIST" | "RUBRICA";
export type EstadoVersion =
  | "BORRADOR"
  | "EN_REVISION"
  | "OBSERVADO"
  | "VALIDADO";

export type VersionResumen = {
  id: string;
  numero: number;
  estado: EstadoVersion;
  creado_en: string;
};

export type Instrumento = {
  id: string;
  taller_id: string;
  anio_escolar_id: string;
  nombre: string;
  tipo: TipoInstrumento;
  descripcion: string;
  versiones: VersionResumen[];
  creado_en: string;
};

export type Nivel = {
  id: string;
  orden: number;
  nombre: string;
  descripcion: string;
  puntaje: number;
};

export type Criterio = {
  id: string;
  orden: number;
  nombre: string;
  descripcion: string;
  puntaje_maximo: number;
  niveles: Nivel[];
};

export type VersionDetalle = {
  id: string;
  instrumento_id: string;
  numero: number;
  estado: EstadoVersion;
  creado_en: string;
  criterios: Criterio[];
  enviada_en?: string | null;
  enviada_por_nombre?: string | null;
  revisada_en?: string | null;
  revisada_por_nombre?: string | null;
  observaciones?: string | null;
};

export type DefinicionEntrada = {
  criterios: {
    nombre: string;
    descripcion: string;
    puntaje_maximo: number;
    niveles: { nombre: string; descripcion: string; puntaje: number }[];
  }[];
};

export function listarInstrumentos(
  establecimientoId: string,
  tallerId: string,
): Promise<Instrumento[]> {
  return pedir<Instrumento[]>(
    `/api/establecimientos/${establecimientoId}/talleres/${tallerId}/instrumentos`,
  );
}

export function crearInstrumento(
  establecimientoId: string,
  tallerId: string,
  datos: { nombre: string; tipo: TipoInstrumento; descripcion: string },
): Promise<Instrumento> {
  return pedir<Instrumento>(
    `/api/establecimientos/${establecimientoId}/talleres/${tallerId}/instrumentos`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(datos),
    },
  );
}

export function eliminarInstrumento(
  establecimientoId: string,
  instrumentoId: string,
): Promise<void> {
  return pedir<void>(
    `/api/establecimientos/${establecimientoId}/instrumentos/${instrumentoId}`,
    { method: "DELETE" },
  );
}

export function crearVersionInstrumento(
  establecimientoId: string,
  instrumentoId: string,
): Promise<VersionDetalle> {
  return pedir<VersionDetalle>(
    `/api/establecimientos/${establecimientoId}/instrumentos/${instrumentoId}/versiones`,
    { method: "POST" },
  );
}

export function obtenerVersionInstrumento(
  establecimientoId: string,
  instrumentoId: string,
  versionId: string,
): Promise<VersionDetalle> {
  return pedir<VersionDetalle>(
    `/api/establecimientos/${establecimientoId}/instrumentos/${instrumentoId}/versiones/${versionId}`,
  );
}

export function definirVersionInstrumento(
  establecimientoId: string,
  instrumentoId: string,
  versionId: string,
  datos: DefinicionEntrada,
): Promise<VersionDetalle> {
  return pedir<VersionDetalle>(
    `/api/establecimientos/${establecimientoId}/instrumentos/${instrumentoId}/versiones/${versionId}`,
    {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(datos),
    },
  );
}

export function enviarVersionRevision(
  establecimientoId: string,
  instrumentoId: string,
  versionId: string,
): Promise<VersionDetalle> {
  return pedir<VersionDetalle>(
    `/api/establecimientos/${establecimientoId}/instrumentos/${instrumentoId}/versiones/${versionId}/enviar-revision`,
    { method: "POST" },
  );
}

export function revisarVersion(
  establecimientoId: string,
  instrumentoId: string,
  versionId: string,
  datos: { resultado: "OBSERVADO" | "VALIDADO"; observaciones?: string },
): Promise<VersionDetalle> {
  return pedir<VersionDetalle>(
    `/api/establecimientos/${establecimientoId}/instrumentos/${instrumentoId}/versiones/${versionId}/revisar`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(datos),
    },
  );
}
