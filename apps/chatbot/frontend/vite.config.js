import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import contentSecurityPolicy from './content-security-policy.json'

const productionCsp = contentSecurityPolicy.join('; ')

// Vite injects one fixed inline React Fast Refresh preamble in development.
// Allow only that exact script by hash; this does not enable arbitrary inline JS.
const developmentCsp = productionCsp.replace(
  "script-src 'self'",
  "script-src 'self' 'sha256-Z2/iFzh9VMlVkEOar1f/oSHWwQk3ve1qk/C2WdsC4Xk='",
)

const apiProxy = {
  '/api': {
    target: 'http://127.0.0.1:8000',
    changeOrigin: true,
  },
}

export default defineConfig({
  plugins: [react()],
  build: {
    sourcemap: false,
  },
  server: {
    port: 5173,
    headers: { 'Content-Security-Policy': developmentCsp },
    proxy: apiProxy,
  },
  preview: {
    port: 4173,
    headers: { 'Content-Security-Policy': productionCsp },
    proxy: apiProxy,
  },
})

