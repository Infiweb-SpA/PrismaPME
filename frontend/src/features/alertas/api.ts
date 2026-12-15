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
