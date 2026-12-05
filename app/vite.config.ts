import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  // The design system lives beside the app (../design-system), so the app always
  // uses the designer's latest tokens and SVGs rather than a copy.
  server: { fs: { allow: ['..'] } },
})
