import { pedir } from "../../shared/api/cliente";

export type CampoDestino =
  | "run"
  | "periodo"
  | "asignatura"
  | "nota"
  | "asistencia"
  | "anotacion";

export type Mapeo = Partial<Record<CampoDestino, string>>;

export type PlantillaImportacion = {
  id: string;
  nombre: string;
  descripcion: string;
  mapeo: Mapeo;
  creado_en: string;
};

export type FilaPrevia = {
  numero: number;
  run: string;
  estudiante_id: string | null;
  estudiante: string | null;
  periodo: string;
  asignatura: string;
  nota: number | null;
  asistencia: number | null;
  anotacion: string | null;
  valida: boolean;
  errores: string[];
};

export type PreviaImportacion = {
  columnas: string[];
  total_filas: number;
  validas: number;
  invalidas: number;
  filas: FilaPrevia[];
};

export type IngestaAppoderado = {
  id: string;
  anio_escolar_id: string;
  plantilla_id: string | null;
  nombre_archivo: string;
  total_filas: number;
  registros_creados: number;
  creado_en: string;
};

const BASE = "/api/establecimientos";

export function listarPlantillas(establecimientoId: string): Promise<PlantillaImportacion[]> {
  return pedir<PlantillaImportacion[]>(
    `${BASE}/${establecimientoId}/plantillas-importacion`,
  );
}

export function crearPlantilla(
  establecimientoId: string,
  datos: { nombre: string; descripcion: string; mapeo: Mapeo },
): Promise<PlantillaImportacion> {
  return pedir<PlantillaImportacion>(
    `${BASE}/${establecimientoId}/plantillas-importacion`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(datos),
    },
  );
}

export function eliminarPlantilla(
  establecimientoId: string,
  plantillaId: string,
): Promise<void> {
  return pedir<void>(
    `${BASE}/${establecimientoId}/plantillas-importacion/${plantillaId}`,
    { method: "DELETE" },
  );
}

export function detectarColumnas(
  establecimientoId: string,
  archivo: File,
): Promise<{ columnas: string[] }> {
  const formulario = new FormData();
  formulario.append("archivo", archivo);
  return pedir<{ columnas: string[] }>(
    `${BASE}/${establecimientoId}/importaciones/columnas`,
    { method: "POST", body: formulario },
  );
}

function formularioImportacion(
  archivo: File,
  anioEscolarId: string,
  mapeo: Mapeo,
  plantillaId?: string,
): FormData {
  const formulario = new FormData();
  formulario.append("archivo", archivo);
  formulario.append("anio_escolar_id", anioEscolarId);
  formulario.append("mapeo", JSON.stringify(mapeo));
  if (plantillaId) {
    formulario.append("plantilla_id", plantillaId);
  }
  return formulario;
}

export function previsualizarImportacion(
  establecimientoId: string,
  datos: { archivo: File; anioEscolarId: string; mapeo: Mapeo },
): Promise<PreviaImportacion> {
  return pedir<PreviaImportacion>(
    `${BASE}/${establecimientoId}/importaciones/previsualizar`,
    {
      method: "POST",
      body: formularioImportacion(
        datos.archivo,
        datos.anioEscolarId,
        datos.mapeo,
      ),
    },
  );
}

export function confirmarImportacion(
  establecimientoId: string,
  datos: {
    archivo: File;
    anioEscolarId: string;
    mapeo: Mapeo;
    plantillaId?: string;
  },
): Promise<IngestaAppoderado> {
  return pedir<IngestaAppoderado>(
    `${BASE}/${establecimientoId}/importaciones`,
    {
      method: "POST",
      body: formularioImportacion(
        datos.archivo,
        datos.anioEscolarId,
        datos.mapeo,
        datos.plantillaId,
      ),
    },
  );
}

export function listarIngestas(
  establecimientoId: string,
  anioEscolarId: string,
): Promise<IngestaAppoderado[]> {
  return pedir<IngestaAppoderado[]>(
    `${BASE}/${establecimientoId}/ingestas?anio_escolar_id=${encodeURIComponent(anioEscolarId)}`,
  );
}
