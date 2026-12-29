import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// The built files are shipped in dist/, so playing needs only Python.
// While developing, the Python server answers /api on its usual port.
export default defineConfig({
  plugins: [react()],
  build: { outDir: "dist", emptyOutDir: true, assetsInlineLimit: 0 },
  server: { port: 5173, proxy: { "/api": { target: "http://127.0.0.1:8350", changeOrigin: true, headers: { Origin: "http://127.0.0.1:8350" } } } },
});
