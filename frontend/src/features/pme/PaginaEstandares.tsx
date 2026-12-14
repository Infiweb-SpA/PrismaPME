import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useEffect, useState } from "react";

import { ErrorApi } from "../../shared/api/cliente";
import { listarAnios } from "../nucleo/api";
import { useEstablecimiento } from "../nucleo/contextoEstablecimiento";
import {
  obtenerCatalogo,
  obtenerSeleccion,
  retirarEstandar,
  seleccionarEstandar,
  type EstandarCatalogo,
} from "./api";

function mensajeDeError(error: unknown): string | null {
  if (!error) {
    return null;
  }
  if (error instanceof ErrorApi) {
    return `${error.message}. ${error.detalle}`;
  }
  return error instanceof Error ? error.message : "No se pudo cargar el catálogo.";
}

function Alerta({ error }: { error: unknown }) {
  const mensaje = mensajeDeError(error);
  if (!mensaje) {
    return null;
  }
  return (
    <p className="alerta alerta--error" role="alert">
      {mensaje}
    </p>
  );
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
  const consultas = useQueryClient();
  const { seleccionado } = useEstablecimiento();
  const establecimientoId = seleccionado?.id ?? "";

  const catalogo = useQuery({
    queryKey: ["catalogo-estandares"],
    queryFn: obtenerCatalogo,
  });

  const anios = useQuery({
    queryKey: ["anios", establecimientoId],
    queryFn: () => listarAnios(establecimientoId),
    enabled: Boolean(seleccionado),
  });
  const [anioId, setAnioId] = useState("");
  useEffect(() => {
    if (anioId || !anios.data?.length) {
      return;
    }
    const activo = anios.data.find((anio) => anio.estado === "ACTIVO");
    setAnioId(activo?.id ?? anios.data[0].id);
  }, [anios.data, anioId]);

  const anio = anios.data?.find((item) => item.id === anioId) ?? null;
  const soloLectura = anio?.estado === "CERRADO";

  const seleccion = useQuery({
    queryKey: ["seleccion-pme", establecimientoId, anioId],
    queryFn: () => obtenerSeleccion(establecimientoId, anioId),
    enabled: Boolean(seleccionado && anioId),
  });
  const estandaresSeleccionados = seleccion.data?.estandares ?? [];
  const codigosSeleccionados = new Set(
    estandaresSeleccionados.map((estandar) => estandar.codigo),
  );

  function refrescarSeleccion() {
    return consultas.invalidateQueries({
      queryKey: ["seleccion-pme", establecimientoId, anioId],
    });
  }

  const seleccionar = useMutation({
    mutationFn: (codigo: string) =>
      seleccionarEstandar(establecimientoId, anioId, codigo),
    onSuccess: refrescarSeleccion,
  });

  const retirar = useMutation({
    mutationFn: (codigo: string) =>
      retirarEstandar(establecimientoId, anioId, codigo),
    onSuccess: refrescarSeleccion,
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
        <h3>Selección anual del PME</h3>
        {!seleccionado ? (
          <p className="texto-tenue">
            Selecciona un establecimiento en la cabecera para elegir los estándares
            del año.
          </p>
        ) : (
          <>
            <label className="campo">
              <span>Año escolar</span>
              <select
                value={anioId}
                onChange={(evento) => setAnioId(evento.target.value)}
              >
                {(anios.data ?? []).map((item) => (
                  <option key={item.id} value={item.id}>
                    {item.nombre}
                    {item.estado === "CERRADO" ? " (cerrado)" : ""}
                  </option>
                ))}
              </select>
            </label>
            <Alerta error={seleccion.error} />
            <Alerta error={seleccionar.error} />
            <Alerta error={retirar.error} />
            {seleccion.isPending && anioId ? (
              <p className="texto-tenue">Cargando selección…</p>
            ) : null}
            {seleccion.data ? (
              <p className="texto-tenue">
                {seleccion.data.total} estándares seleccionados en el año.
                {soloLectura ? " El año está cerrado: solo lectura." : ""}
              </p>
            ) : null}
            {estandaresSeleccionados.length > 0 ? (
              <table className="tabla">
                <thead>
                  <tr>
                    <th>Código</th>
                    <th>Estándar seleccionado</th>
                    <th />
                  </tr>
                </thead>
                <tbody>
                  {estandaresSeleccionados.map((estandar) => (
                    <tr key={estandar.codigo}>
                      <td>{estandar.codigo}</td>
                      <td>{estandar.enunciado}</td>
                      <td className="tabla__acciones">
                        {!soloLectura ? (
                          <button
                            type="button"
                            className="boton boton--mini"
                            disabled={retirar.isPending}
                            onClick={() => retirar.mutate(estandar.codigo)}
                          >
                            Retirar
                          </button>
                        ) : null}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            ) : null}
          </>
        )}
      </section>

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
                    <th>Selección</th>
                  </tr>
                </thead>
                <tbody>
                  {subdimension.estandares.map((estandar) => {
                    const estaSeleccionado = codigosSeleccionados.has(
                      estandar.codigo,
                    );
                    return (
                      <tr key={estandar.codigo}>
                        <td>{estandar.codigo}</td>
                        <td>{estandar.enunciado}</td>
                        <td>{estandar.fuente_pagina}</td>
                        <td>
                          {!seleccionado ? (
                            <span className="texto-tenue">—</span>
                          ) : estaSeleccionado ? (
                            soloLectura ? (
                              <span className="insignia insignia--activo">
                                Seleccionado
                              </span>
                            ) : (
                              <button
                                type="button"
                                className="boton boton--mini boton--secundario"
                                disabled={retirar.isPending}
                                onClick={() => retirar.mutate(estandar.codigo)}
                              >
                                Retirar
                              </button>
                            )
                          ) : soloLectura ? (
                            <span className="texto-tenue">—</span>
                          ) : (
                            <button
                              type="button"
                              className="boton boton--mini boton--primario"
                              disabled={seleccionar.isPending}
                              onClick={() => seleccionar.mutate(estandar.codigo)}
                            >
                              Seleccionar
                            </button>
                          )}
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          ))}
        </section>
      ))}
    </div>
  );
}
