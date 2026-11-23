/// <reference types="vitest/config" />
import tailwindcss from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// The API in development: `gcloud run services proxy` to Cloud Run, or a local uvicorn, on this port
const API_TARGET = 'http://localhost:8080'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: {
    // Forward API paths so the browser sees one origin, as in production, and needs no CORS
    proxy: {
      '/searches': API_TARGET,
      '/health': API_TARGET,
    },
  },
  // FastAPI serves this folder at /, in local runs and in the Docker image
  build: {
    outDir: '../static',
    emptyOutDir: true,
  },
  test: {
    // A simulated browser DOM, so components can render inside Node
    environment: 'jsdom',
    setupFiles: ['./src/test/setup.ts'],
  },
})
