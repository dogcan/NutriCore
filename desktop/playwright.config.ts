import { defineConfig } from '@playwright/test'

export default defineConfig({
  testDir: './tests',
  workers: 1,
  use: { channel: 'msedge', baseURL: 'http://127.0.0.1:1420' },
  webServer: { command:'npm run build && npm run preview', url:'http://127.0.0.1:1420', reuseExistingServer:false }
})
