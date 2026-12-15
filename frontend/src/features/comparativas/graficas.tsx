export type DatoBarra = {
  etiqueta: string;
  valor: number | null;
};

export type PuntoLinea = {
  etiqueta: string;
  valor: number | null;
};

export type SerieLinea = {
  nombre: string;
  color: string;
  puntos: PuntoLinea[];
};

function recortar(texto: string, maximo: number): string {
  if (texto.length <= maximo) return texto;
  return `${texto.slice(0, maximo - 1)}…`;
}

function formatear(valor: number, unidad?: string): string {
  const numero = Number.isInteger(valor) ? String(valor) : valor.toFixed(2);
  return `${numero}${unidad ?? ""}`;
}

export function GraficaBarras({
  titulo,
  datos,
  unidad,
  maximo,
}: {
  titulo: string;
  datos: DatoBarra[];
  unidad?: string;
  maximo?: number;
}) {
  const alto = Math.max(datos.length * 34 + 10, 54);
  const ancho = 540;
  const inicioBarra = 150;
  const anchoBarra = 310;
  const tope =
    maximo ?? Math.max(1, ...datos.map((dato) => dato.valor ?? 0));

  return (
    <figure className="grafica">
      <figcaption>{titulo}</figcaption>
      <svg
        role="img"
        aria-label={titulo}
        viewBox={`0 0 ${ancho} ${alto}`}
        className="grafica__svg"
      >
        {datos.length === 0 ? (
          <text x={0} y={22} className="grafica__vacio">
            Sin datos para graficar.
          </text>
        ) : (
          datos.map((dato, indice) => {
            const y = indice * 34 + 8;
            const proporcion =
              dato.valor === null ? 0 : Math.min(dato.valor, tope) / tope;
            const anchoValor = dato.valor === null ? 0 : Math.max(2, proporcion * anchoBarra);
            return (
              <g key={dato.etiqueta}>
                <title>
                  {`${dato.etiqueta}: ${
                    dato.valor === null ? "sin datos" : formatear(dato.valor, unidad)
                  }`}
                </title>
                <text x={0} y={y + 16} className="grafica__etiqueta">
                  {recortar(dato.etiqueta, 24)}
                </text>
                <rect
                  x={inicioBarra}
                  y={y + 3}
                  width={anchoBarra}
                  height={16}
                  rx={4}
                  className="grafica__fondo"
                />
                <rect
                  x={inicioBarra}
                  y={y + 3}
                  width={anchoValor}
                  height={16}
                  rx={4}
                  className="grafica__barra"
                />
                <text
                  x={inicioBarra + anchoBarra + 8}
                  y={y + 16}
                  className="grafica__valor"
                >
                  {dato.valor === null ? "—" : formatear(dato.valor, unidad)}
                </text>
              </g>
            );
          })
        )}
      </svg>
    </figure>
  );
}

export function GraficaLinea({
  titulo,
  series,
  maximo = 100,
}: {
  titulo: string;
  series: SerieLinea[];
  maximo?: number;
}) {
  const ancho = 540;
  const alto = 230;
  const izquierda = 42;
  const derecha = 518;
  const arriba = 16;
  const abajo = 192;
  const etiquetas = series[0]?.puntos.map((punto) => punto.etiqueta) ?? [];
  const cantidad = Math.max(etiquetas.length, 1);
  const paso = cantidad > 1 ? (derecha - izquierda) / (cantidad - 1) : 0;
  const posicionX = (indice: number) =>
    cantidad > 1 ? izquierda + indice * paso : (izquierda + derecha) / 2;
  const posicionY = (valor: number) =>
    abajo - (Math.max(0, Math.min(valor, maximo)) / maximo) * (abajo - arriba);

  const niveles = [0, maximo / 2, maximo];
  const hayDatos = series.some((serie) =>
    serie.puntos.some((punto) => punto.valor !== null),
  );

  return (
    <figure className="grafica">
      <figcaption>{titulo}</figcaption>
      <svg
        role="img"
        aria-label={titulo}
        viewBox={`0 0 ${ancho} ${alto}`}
        className="grafica__svg"
      >
        {niveles.map((nivel) => (
          <g key={nivel}>
            <line
              x1={izquierda}
              x2={derecha}
              y1={posicionY(nivel)}
              y2={posicionY(nivel)}
              className="grafica__rejilla"
            />
            <text
              x={izquierda - 8}
              y={posicionY(nivel) + 4}
              textAnchor="end"
              className="grafica__etiqueta"
            >
              {formatear(nivel)}
            </text>
          </g>
        ))}
        {etiquetas.map((etiqueta, indice) => (
          <text
            key={etiqueta}
            x={posicionX(indice)}
            y={abajo + 24}
            textAnchor="middle"
            className="grafica__etiqueta"
          >
            {etiqueta}
          </text>
        ))}
        {!hayDatos ? (
          <text
            x={(izquierda + derecha) / 2}
            y={(arriba + abajo) / 2}
            textAnchor="middle"
            className="grafica__vacio"
          >
            Sin datos para graficar.
          </text>
        ) : null}
        {series.map((serie) => {
          const puntos = serie.puntos
            .map((punto, indice) => ({
              ...punto,
              x: posicionX(indice),
              y: punto.valor === null ? null : posicionY(punto.valor),
            }))
            .filter((punto) => punto.y !== null);
          const cadena = puntos
            .map((punto, indice) => `${indice === 0 ? "M" : "L"} ${punto.x} ${punto.y}`)
            .join(" ");
          return (
            <g key={serie.nombre}>
              {puntos.length > 1 ? (
                <path
                  d={cadena}
                  fill="none"
                  stroke={serie.color}
                  strokeWidth={2.5}
                  className="grafica__linea"
                />
              ) : null}
              {puntos.map((punto) => (
                <circle
                  key={`${serie.nombre}-${punto.etiqueta}`}
                  cx={punto.x}
                  cy={punto.y ?? 0}
                  r={5}
                  fill={serie.color}
                  className="grafica__punto"
                >
                  <title>{`${serie.nombre} · ${punto.etiqueta}: ${formatear(
                    punto.valor ?? 0,
                  )}`}</title>
                </circle>
              ))}
            </g>
          );
        })}
      </svg>
      <div className="grafica__leyenda">
        {series.map((serie) => (
          <span key={serie.nombre} className="grafica__leyenda-item">
            <i
              className="grafica__muestra"
              style={{ backgroundColor: serie.color }}
              aria-hidden="true"
            />
            {serie.nombre}
          </span>
        ))}
      </div>
    </figure>
  );
}
