import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// In development, API calls are forwarded to the FastAPI server on port 8000.
const api = 'http://localhost:8000'
export default defineConfig({
  plugins: [react()],
  // a new build id makes phones pick up the new service worker (and app)
  define: { __BUILD__: JSON.stringify(String(Date.now())) },
  server: { proxy: { '/predict': api, '/chat': api, '/health': api, '/treatments': api } },
})
