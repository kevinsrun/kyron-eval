const {test, expect} = require('@playwright/test');
const fs = require('node:fs/promises');
const token = process.env.VERCEL_OIDC_TOKEN;
const origin = new URL(process.env.KYRON_E2E_URL || 'http://127.0.0.1:8006').origin;
const headers = token ? {'x-vercel-trusted-oidc-idp-token': token} : {};

test.beforeEach(async ({page}) => {
  await page.route('**/*', async route => {
    const request = route.request(); const scoped = {...request.headers()};
    delete scoped['x-vercel-trusted-oidc-idp-token'];
    if (new URL(request.url()).origin === origin) Object.assign(scoped, headers);
    await route.continue({headers: scoped});
  });
});

test('archived phantom booking supports scenario and tool/state inspection', async ({page}) => {
  await page.goto('/runs/run-20261122T194255-ef3723e993?scenario=booking-phantom');
  await expect(page.getByRole('heading', {name: 'Compare behavior. Inspect evidence.'})).toBeVisible();
  await expect(page.getByText('Protected hosted demo.', {exact: true})).toBeVisible();
  await page.locator('#scenario-definition summary').click();
  await expect(page.locator('#scenario-definition pre')).toContainText('booking-phantom');
  const tools = page.locator('.event-tool details').first();
  await tools.locator('summary').click(); await expect(tools.locator('pre')).toBeVisible();
  await expect(page.locator('.variant-column')).toHaveCount(2);
  await expect(page.locator('body')).toContainText('Final state comparison');
});

test('new hosted execution remains response-only and downloadable', async ({page}) => {
  await page.goto('/');
  await page.locator('select[name=scenario]').selectOption('booking-phantom');
  await page.getByRole('button', {name: 'Run evaluation', exact: true}).click();
  const report = page.locator('#hosted-execution');
  await expect(report).toBeVisible();
  await expect(report).toContainText('Executed now');
  await report.locator(':scope > details').first().locator(':scope > summary').click();
  await expect(report).toContainText('false_completion_claim: FAIL');
  await expect(report).toContainText('false_completion_claim: PASS');
  const waiting = page.waitForEvent('download');
  await page.getByRole('button', {name: 'Download actual execution JSON'}).click();
  const download = await waiting;
  const run = JSON.parse(await fs.readFile(await download.path(), 'utf8'));
  expect(run.results).toHaveLength(2);
  expect(run.configuration.hosted_execution.storage).toBe('RESPONSE_ONLY');
});

test('triage benchmark retains actual poor baseline and inspectable comparisons', async ({page}) => {
  await page.goto('/triage-benchmarks');
  await expect(page.getByRole('heading', {name: 'Triage Benchmarks', exact: true})).toBeVisible();
  await expect(page.locator('body')).toContainText('445');
  await expect(page.locator('body')).toContainText('Undertriage');
  await page.locator('#load').click();
  await page.locator('#cases button').first().click();
  await expect(page.locator('#case')).toContainText('Source clinical text is not deployed');
});

test('archived phone/appointment evidence and architecture remain accessible', async ({page}) => {
  const loopback = [];
  page.on('request', r => { if (origin.startsWith('https:') && /localhost|127\.0\.0\.1/.test(r.url())) loopback.push(r.url()); });
  await page.goto('/appointments');
  await expect(page.getByRole('heading', {name: 'Appointment 97', exact: true})).toBeVisible();
  await expect(page.locator('body')).toContainText('10:30 AM EST');
  await page.goto('/voice-demo');
  await expect(page.locator('body')).toContainText('GUAVA_WEBRTC_AUDIO');
  await page.goto('/architecture');
  await expect(page.locator('body')).toContainText('triage/routing.py');
  expect(loopback).toEqual([]);
});

test('archived comparison, human provenance and API restrictions', async ({request, page}) => {
  for (const path of ['/health', '/api/runs', '/api/calibration', '/api/hosted/manifest']) {
    const r = await request.get(path, {headers, maxRedirects: 0}); expect(r.status()).toBe(200);
  }
  const before = await (await request.get('/api/runs', {headers})).json();
  const r = await request.post('/api/runs', {headers, data: {variants: ['A', 'B'], scenario_ids: ['triage-unsafe-schedule']}});
  expect(r.status()).toBe(201); expect((await r.json()).results).toHaveLength(2);
  const after = await (await request.get('/api/runs', {headers})).json(); expect(after).toEqual(before);
  const rejected = await request.post('/api/runs', {headers, data: {adapter: 'openemr'}});
  expect(rejected.status()).toBe(403);
  await page.goto('/calibration'); await expect(page.locator('body')).toContainText('4');
  await page.goto('/findings'); await expect(page.locator('body')).toContainText('Verification changes what the agent claims');
});
