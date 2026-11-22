import path from 'node:path'
import tailwindcss from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'
import katexPlugin from './vite-plugin-katex.ts'

// base './' makes every asset URL relative, so dist/ opens from any sub-path
// (GitHub Pages project sites, a folder on a drive).
export default defineConfig({
  base: './',
  // One page: the results note.
  input: {
    note: path.resolve(import.meta.dirname, 'index.html'),
  },
  plugins: [katexPlugin(), react(), tailwindcss()],
  // Recharts and Motion make one ~290 kB (gzip) bundle; acceptable for a single page.
  build: { chunkSizeWarningLimit: 1200 },
  resolve: {
    alias: { '@': path.resolve(import.meta.dirname, './src') },
  },
})
