import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'
import { defineConfig } from 'vite'

export default defineConfig({
  plugins: [react(), tailwindcss()],
  // The backend only allows this origin (FRONTEND_ORIGIN), so never drift to another port.
  server: { port: 5173, strictPort: true },
  build: {
    // The chart library is loaded only when a chart is shown; it is about 1 MB on its own.
    chunkSizeWarningLimit: 1200,
  },
  test: {
    environment: 'jsdom',
    env: { VITE_USE_MOCK: 'false' },
  },
})
