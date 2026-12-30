import { defineConfig } from 'vitest/config'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'
import {env} from 'node:process'

export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: { proxy: Object.fromEntries(['/dictionary', '/reading', '/study-session', '/markdown', '/health', '/items', '/library', '/catalog', '/documents', '/resources', '/media', '/translate', '/translations', '/sources', '/exam-sets', '/question-bank', '/questions', '/session', '/answers', '/reviews', '/stats', '/import', '/export', '/exam', '/seed.csv'].map(path => [path, env.LINGUAFORGE_API||'http://127.0.0.1:8001'])) },
  test: { environment: 'jsdom', setupFiles: ['./src/test-setup.ts'], include:['src/**/*.test.{ts,tsx}'] },
})
