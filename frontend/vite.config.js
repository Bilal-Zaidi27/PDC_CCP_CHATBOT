import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'

export default defineConfig({
  plugins: [react(), tailwindcss()],
  // The backend allows this exact port, so fail instead of picking another one.
  server: { port: 5173, strictPort: true },
})
