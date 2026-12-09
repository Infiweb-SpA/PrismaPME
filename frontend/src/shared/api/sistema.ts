import { pedir } from "./cliente";

export type EstadoSalud = {
  status: string;
  app: string;
  version: string;
  environment: string;
};

export type InformacionVersion = {
  name: string;
  version: string;
  environment: string;
};

export function obtenerSalud(): Promise<EstadoSalud> {
  return pedir<EstadoSalud>("/health");
}

export function obtenerVersion(): Promise<InformacionVersion> {
  return pedir<InformacionVersion>("/version");
}
