/// <reference types="vitest/config" />
import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  server: {
    // In sviluppo il browser parla con Vite (porta 5173); le chiamate /api
    // vengono girate al backend Rust, così non servono impostazioni CORS.
    proxy: { "/api": "http://localhost:8080" },
  },
  test: {
    environment: "jsdom",
    setupFiles: ["./src/setup-test.ts"],
  },
});
