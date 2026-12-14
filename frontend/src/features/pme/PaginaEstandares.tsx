import { useQuery } from "@tanstack/react-query";
import { useState } from "react";

import { ErrorApi } from "../../shared/api/cliente";
import { obtenerCatalogo, type EstandarCatalogo } from "./api";

function mensajeDeError(error: unknown): string {
  if (error instanceof ErrorApi) {
    return error.detalle || error.message;
  }
  return error instanceof Error ? error.message : "No se pudo cargar el catálogo.";
}

function coincide(estandar: EstandarCatalogo, texto: string): boolean {
  const buscado = texto.trim().toLowerCase();
  if (!buscado) {
    return true;
  }
  return (
    estandar.codigo.toLowerCase().includes(buscado) ||
    estandar.enunciado.toLowerCase().includes(buscado)
  );
}

export function PaginaEstandares() {
  const catalogo = useQuery({
    queryKey: ["catalogo-estandares"],
    queryFn: obtenerCatalogo,
  });
  const [busqueda, setBusqueda] = useState("");

  if (catalogo.isPending) {
    return (
      <div className="pagina__pila">
        <p className="texto-tenue">Cargando catálogo…</p>
      </div>
    );
  }

  if (catalogo.isError) {
    return (
      <div className="pagina__pila">
        <p className="alerta alerta--error" role="alert">
          {mensajeDeError(catalogo.error)}
        </p>
      </div>
    );
  }

  const datos = catalogo.data;
  const visibles = datos.dimensiones
    .map((dimension) => ({
      ...dimension,
      subdimensiones: dimension.subdimensiones
        .map((subdimension) => ({
          ...subdimension,
          estandares: subdimension.estandares.filter((estandar) =>
            coincide(estandar, busqueda),
          ),
        }))
        .filter((subdimension) => subdimension.estandares.length > 0),
    }))
    .filter((dimension) => dimension.subdimensiones.length > 0);

  const mostrados = visibles.reduce(
    (total, dimension) =>
      total +
      dimension.subdimensiones.reduce(
        (suma, subdimension) => suma + subdimension.estandares.length,
        0,
      ),
    0,
  );

  return (
    <div className="pagina__pila">
      <header className="pagina__cabecera">
        <div>
          <h2>Estándares indicativos</h2>
          <p>
            {datos.total_estandares} estándares en {datos.dimensiones.length}{" "}
            dimensiones y 12 subdimensiones. Cada uno con la página del PDF oficial.
          </p>
        </div>
      </header>

      <section className="tarjeta">
        <p className="texto-tenue">
          Fuente: {datos.fuente_documento} · <code>{datos.fuente_archivo}</code>
        </p>
        <label className="campo">
          <span>Buscar estándar</span>
          <input
            value={busqueda}
            onChange={(evento) => setBusqueda(evento.target.value)}
            placeholder="Código o texto (por ejemplo, convivencia)"
          />
        </label>
        {busqueda.trim() ? (
          <p className="texto-tenue">
            Mostrando {mostrados} de {datos.total_estandares} estándares.
          </p>
        ) : null}
      </section>

      {visibles.length === 0 ? (
        <p className="texto-tenue">Ningún estándar coincide con la búsqueda.</p>
      ) : null}

      {visibles.map((dimension) => (
        <section className="tarjeta" key={dimension.numero}>
          <h3>
            Dimensión {dimension.numero} · {dimension.nombre}
          </h3>
          {dimension.subdimensiones.map((subdimension) => (
            <div key={subdimension.numero} className="estandares__bloque">
              <h4>
                {subdimension.numero} · {subdimension.nombre}
              </h4>
              <table className="tabla">
                <thead>
                  <tr>
                    <th>Código</th>
                    <th>Estándar</th>
                    <th>Pág. PDF</th>
                  </tr>
                </thead>
                <tbody>
                  {subdimension.estandares.map((estandar) => (
                    <tr key={estandar.codigo}>
                      <td>{estandar.codigo}</td>
                      <td>{estandar.enunciado}</td>
                      <td>{estandar.fuente_pagina}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ))}
        </section>
      ))}
    </div>
  );
}
