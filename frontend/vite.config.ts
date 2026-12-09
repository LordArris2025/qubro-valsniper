import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

// The API runs on 8000 (uvicorn); in dev the browser talks to Vite and /api is proxied.
export default defineConfig({
  plugins: [react()],
  server: { port: 5173, proxy: { "/api": "http://127.0.0.1:8000" } },
  build: { outDir: "dist", sourcemap: false },
  test: { include: ["tests/unit/**/*.test.ts"] },
});
