import { pedir } from "../../shared/api/cliente";

export type TipoAlerta =
  | "BRECHA_ACADEMICA"
  | "BRECHA_DIA"
  | "HABILIDAD"
  | "CONVIVENCIA";

export type OperadorAlerta =
  | "MENOR_QUE"
  | "MENOR_O_IGUAL"
  | "MAYOR_QUE"
  | "MAYOR_O_IGUAL";

export type DestinatarioAlerta =
  | "DIRECTOR"
  | "UTP"
  | "DOCENTE"
  | "PSICOSOCIAL";

export type EstadoAlerta =
  | "ABIERTA"
  | "EN_REVISION"
  | "RESUELTA"
  | "DESCARTADA";

export const TIPOS_ALERTA: { valor: TipoAlerta; etiqueta: string }[] = [
  { valor: "BRECHA_ACADEMICA", etiqueta: "Brecha académica / asistencia" },
  { valor: "BRECHA_DIA", etiqueta: "Brecha en hito DIA" },
  { valor: "HABILIDAD", etiqueta: "Logro en talleres (%)" },
  { valor: "CONVIVENCIA", etiqueta: "Convivencia formativa" },
];

export const OPERADORES_ALERTA: { valor: OperadorAlerta; etiqueta: string }[] = [
  { valor: "MENOR_QUE", etiqueta: "Menor que" },
  { valor: "MENOR_O_IGUAL", etiqueta: "Menor o igual que" },
  { valor: "MAYOR_QUE", etiqueta: "Mayor que" },
  { valor: "MAYOR_O_IGUAL", etiqueta: "Mayor o igual que" },
];

export const DESTINATARIOS_ALERTA: {
  valor: DestinatarioAlerta;
  etiqueta: string;
}[] = [
  { valor: "DIRECTOR", etiqueta: "Dirección" },
  { valor: "UTP", etiqueta: "UTP" },
  { valor: "DOCENTE", etiqueta: "Docencia" },
  { valor: "PSICOSOCIAL", etiqueta: "Psicosocial" },
];

export const ESTADOS_ALERTA: { valor: EstadoAlerta; etiqueta: string }[] = [
  { valor: "ABIERTA", etiqueta: "Abierta" },
  { valor: "EN_REVISION", etiqueta: "En revisión" },
  { valor: "RESUELTA", etiqueta: "Resuelta" },
  { valor: "DESCARTADA", etiqueta: "Descartada" },
];

export type ReglaAlerta = {
  id: string;
  anio_escolar_id: string;
  nombre: string;
  descripcion: string;
  tipo: TipoAlerta;
  operador: OperadorAlerta;
  umbral: number;
  destinatario: DestinatarioAlerta;
  activa: boolean;
  creado_en: string;
  actualizado_en: string;
};

export type ReglaAlertaEntrada = {
  anio_escolar_id: string;
  nombre: string;
  descripcion: string;
  tipo: TipoAlerta;
  operador: OperadorAlerta;
  umbral: number;
  destinatario: DestinatarioAlerta;
  activa: boolean;
};

export type FiltrosReglaAlerta = {
  anioEscolarId?: string;
  tipo?: TipoAlerta;
  destinatario?: DestinatarioAlerta;
  activa?: boolean;
};

const BASE = "/api/establecimientos";

export function listarReglasAlerta(
  establecimientoId: string,
  filtros?: FiltrosReglaAlerta,
): Promise<ReglaAlerta[]> {
  const parametros = new URLSearchParams();
  if (filtros?.anioEscolarId) {
    parametros.set("anio_escolar_id", filtros.anioEscolarId);
  }
  if (filtros?.tipo) parametros.set("tipo", filtros.tipo);
  if (filtros?.destinatario) {
    parametros.set("destinatario", filtros.destinatario);
  }
  if (filtros?.activa !== undefined) {
    parametros.set("activa", String(filtros.activa));
  }
  const consulta = parametros.toString();
  return pedir<ReglaAlerta[]>(
    `${BASE}/${establecimientoId}/reglas-alerta${consulta ? `?${consulta}` : ""}`,
  );
}

export function crearReglaAlerta(
  establecimientoId: string,
  datos: ReglaAlertaEntrada,
): Promise<ReglaAlerta> {
  return pedir<ReglaAlerta>(`${BASE}/${establecimientoId}/reglas-alerta`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(datos),
  });
}

export function actualizarReglaAlerta(
  establecimientoId: string,
  reglaId: string,
  datos: Partial<Omit<ReglaAlertaEntrada, "anio_escolar_id">>,
): Promise<ReglaAlerta> {
  return pedir<ReglaAlerta>(
    `${BASE}/${establecimientoId}/reglas-alerta/${reglaId}`,
    {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(datos),
    },
  );
}

export function eliminarReglaAlerta(
  establecimientoId: string,
  reglaId: string,
): Promise<void> {
  return pedir<void>(
    `${BASE}/${establecimientoId}/reglas-alerta/${reglaId}`,
    { method: "DELETE" },
  );
}

export type Alerta = {
  id: string;
  anio_escolar_id: string;
  regla_id: string;
  regla_nombre: string;
  tipo: TipoAlerta;
  estudiante_id: string;
  run: string;
  nombres: string;
  apellidos: string;
  curso_id: string;
  curso: string;
  periodo: string;
  valor: number;
  umbral: number;
  operador: OperadorAlerta;
  destinatario: DestinatarioAlerta;
  estado: EstadoAlerta;
  mensaje: string;
  sugerencia: string | null;
  creado_en: string;
  actualizado_en: string;
};

export type GeneracionAlertas = {
  reglas_evaluadas: number;
  alertas_creadas: number;
  alertas_omitidas: number;
};

export type FiltrosAlerta = {
  tipo?: TipoAlerta;
  destinatario?: DestinatarioAlerta;
  estado?: EstadoAlerta;
  cursoId?: string;
};

export function listarAlertas(
  establecimientoId: string,
  anioEscolarId: string,
  filtros?: FiltrosAlerta,
): Promise<Alerta[]> {
  const parametros = new URLSearchParams({ anio_escolar_id: anioEscolarId });
  if (filtros?.tipo) parametros.set("tipo", filtros.tipo);
  if (filtros?.destinatario) {
    parametros.set("destinatario", filtros.destinatario);
  }
  if (filtros?.estado) parametros.set("estado", filtros.estado);
  if (filtros?.cursoId) parametros.set("curso_id", filtros.cursoId);
  return pedir<Alerta[]>(
    `${BASE}/${establecimientoId}/alertas?${parametros.toString()}`,
  );
}

export function generarAlertas(
  establecimientoId: string,
  anioEscolarId: string,
): Promise<GeneracionAlertas> {
  return pedir<GeneracionAlertas>(
    `${BASE}/${establecimientoId}/alertas/generar`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ anio_escolar_id: anioEscolarId }),
    },
  );
}

export function actualizarEstadoAlerta(
  establecimientoId: string,
  alertaId: string,
  estado: EstadoAlerta,
): Promise<Alerta> {
  return pedir<Alerta>(
    `${BASE}/${establecimientoId}/alertas/${alertaId}`,
    {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ estado }),
    },
  );
}
