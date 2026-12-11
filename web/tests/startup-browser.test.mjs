// Starts its own Vite dev server without VITE_PLAYBACK_API_BASE_URL, so it needs
// no running frontend or API.
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { mkdtemp, rm } from 'node:fs/promises'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { fileURLToPath } from 'node:url'
import { chromium } from 'playwright'
import { createServer } from 'vite'
import { dismissInitialTutorial } from './browser-setup.mjs'

const web = fileURLToPath(new URL('../', import.meta.url))

async function unconfiguredFrontend() {
  // An empty env directory keeps web/.env* files from supplying the address.
  const envDir = await mkdtemp(join(tmpdir(), 'simenv-no-env-'))
  const saved = process.env.VITE_PLAYBACK_API_BASE_URL
  delete process.env.VITE_PLAYBACK_API_BASE_URL
  const server = await createServer({
    root: web, envDir, logLevel: 'silent',
    server: { host: '127.0.0.1', port: 0, strictPort: false },
  })
  await server.listen()
  if (saved !== undefined) process.env.VITE_PLAYBACK_API_BASE_URL = saved
  return {
    url: server.resolvedUrls.local[0],
    async close() { await server.close(); await rm(envDir, { recursive: true, force: true }) },
  }
}

test('without a playback address the app shows the configuration alert and fetches no data', async () => {
  const frontend = await unconfiguredFrontend()
  const browser = await chromium.launch({ headless: true })
  try {
    const page = await browser.newPage()
    await dismissInitialTutorial(page)
    const requests = []
    page.on('request', request => requests.push(request.url()))
    await page.goto(frontend.url, { waitUntil: 'networkidle' })
    const alert = page.getByRole('alert')
    await alert.waitFor()
    assert.match(await alert.textContent(), /Playback API not configured/)
    assert.match(await alert.textContent(), /VITE_PLAYBACK_API_BASE_URL/)
    assert.equal(await page.getByRole('combobox', { name: 'Recorded run' }).count(), 0)
    assert.equal(await page.locator('canvas').count(), 0)
    await page.waitForTimeout(1000)
    const origin = new URL(frontend.url).origin
    const foreign = requests.filter(url => new URL(url).origin !== origin)
    assert.deepEqual(foreign, [], 'no request leaves the frontend origin')
    const data = requests.filter(url => /bundle\.json|\/runs\b|\/scenes?\b|\/frames\b|\/api\//.test(new URL(url).pathname))
    assert.deepEqual(data, [], 'no playback, simulation or bundle request')
  } finally {
    await browser.close()
    await frontend.close()
  }
})
