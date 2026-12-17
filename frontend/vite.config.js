import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  build: {
    outDir: 'dist',
    // Silence the chunk-size warning (recharts + torch are large)
    chunkSizeWarningLimit: 1000,
  },
  server: {
    port: 3000,
    // Dev proxy: forward /api calls to local backend
    // In production, VITE_API_URL is set to the Render backend URL
    proxy: {
      '/api': {
        target: 'http://localhost:8000',
        changeOrigin: true,
      },
    },
  },
})
