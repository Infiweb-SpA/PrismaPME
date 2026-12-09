import { fileURLToPath, URL } from "node:url";

import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

// El frontend habla con el backend por rutas relativas. En desarrollo, Vite
// reenvía /health, /version y /api a FastAPI; en producción se sirve detrás del
// mismo origen (o de un proxy inverso), así que no hay CORS que configurar.
export default defineConfig({
  plugins: [react()],
  resolve: {
    alias: {
      "@": fileURLToPath(new URL("./src", import.meta.url)),
    },
  },
  server: {
    port: 5173,
    proxy: {
      "/health": "http://127.0.0.1:8000",
      "/version": "http://127.0.0.1:8000",
      "/api": "http://127.0.0.1:8000",
    },
  },
});
