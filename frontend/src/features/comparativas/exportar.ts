export type ValorCsv = string | number | boolean | null | undefined;

function celdaCsv(valor: ValorCsv): string {
  const texto = valor === null || valor === undefined ? "" : String(valor);
  if (/[";\r\n]/.test(texto)) {
    return `"${texto.replace(/"/g, '""')}"`;
  }
  return texto;
}

export function generarCsv(filas: ValorCsv[][]): string {
  return (
    "\ufeff" +
    filas.map((fila) => fila.map(celdaCsv).join(";")).join("\r\n") +
    "\r\n"
  );
}

export function descargarCsv(nombreArchivo: string, filas: ValorCsv[][]): void {
  const contenido = generarCsv(filas);
  const blob = new Blob([contenido], { type: "text/csv;charset=utf-8;" });
  const url = URL.createObjectURL(blob);
  const enlace = document.createElement("a");
  enlace.href = url;
  enlace.download = nombreArchivo;
  document.body.appendChild(enlace);
  enlace.click();
  enlace.remove();
  URL.revokeObjectURL(url);
}
