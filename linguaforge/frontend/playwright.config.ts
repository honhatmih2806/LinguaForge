import {defineConfig} from '@playwright/test'
import path from 'node:path'

const python=process.platform==='win32'?'..\\.venv\\Scripts\\python.exe':'../.venv/bin/python'

export default defineConfig({
  testDir:'./e2e',
  fullyParallel:false,
  workers:1,
  timeout:45000,
  use:{baseURL:'http://127.0.0.1:8011',browserName:'chromium',trace:'retain-on-failure'},
  webServer:{command:`"${python}" -m uvicorn backend.main:app --app-dir .. --host 127.0.0.1 --port 8011`,url:'http://127.0.0.1:8011/health',reuseExistingServer:false,env:{LINGUAFORGE_MEANING_CHECK:'none',LINGUAFORGE_DB:path.resolve(`../data/e2e-${process.pid}.db`)},timeout:60000},
})
