import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// In development, API calls are forwarded to the FastAPI server on port 8000.
const api = 'http://localhost:8000'
// DEMO=1 builds a server-free copy (model in the browser only) into dist-demo/
const demo = !!process.env.DEMO
export default defineConfig({
  plugins: [react()],
  base: demo ? './' : '/',
  build: { outDir: demo ? 'dist-demo' : 'dist' },
  define: {
    // a new build id makes phones pick up the new service worker (and app)
    __BUILD__: JSON.stringify(String(Date.now())),
    __DEMO__: JSON.stringify(demo),
  },
  server: { proxy: { '/predict': api, '/chat': api, '/health': api, '/treatments': api } },
})
