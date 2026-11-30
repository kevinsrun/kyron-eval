const {defineConfig} = require('@playwright/test');
module.exports = defineConfig({
  testDir: './tests/e2e', timeout: 45000, workers: 1,
  reporter: [['list'], ['json', {outputFile: process.env.KYRON_E2E_REPORT || 'artifacts/local/hosting/playwright.json'}]],
  use: {baseURL: process.env.KYRON_E2E_URL || 'http://127.0.0.1:8006',
    storageState: process.env.KYRON_E2E_STORAGE_STATE || undefined,
    viewport: {width: 1440, height: 900}, trace: 'off', browserName: 'chromium'}
});
