// Documentation capture: the playback preview at the top of docs/playback.md.
// Taken from a real recorded run, not from fixtures. Run from web/ while the
// playback stack is up (docker compose -f compose.playback.yml) and at least one
// completed run with a disruption is recorded:
//   SIMENV_WEB_URL=http://localhost:8080 node tests/capture-preview.mjs
import { chromium } from 'playwright'
import { dismissInitialTutorial } from './browser-setup.mjs'

const url = process.env.SIMENV_WEB_URL || 'http://localhost:8080'
const step = process.env.SIMENV_CAPTURE_STEP || '45'
const browser = await chromium.launch({ headless: true })
try {
  const page = await browser.newPage({ viewport: { width: 1440, height: 1000 }, deviceScaleFactor: 1 })
  await dismissInitialTutorial(page)
  await page.goto(url)
  const runs = page.getByRole('combobox', { name: 'Recorded run' })
  await runs.waitFor({ timeout: 60000 })
  const run = await runs.locator('option').evaluateAll(options =>
    options.find(option => option.value && !option.textContent.startsWith('Automatic'))?.value)
  if (!run) throw new Error('No recorded run with a disruption found')
  await runs.selectOption(run)
  await page.getByRole('button', { name: 'Pause', exact: true }).click({ timeout: 60000 })
  await page.getByRole('slider', { name: 'Simulation step' }).fill(step)
  await page.waitForFunction(value => document.querySelector('[aria-label="Component status"]')?.dataset.period === value, step, { timeout: 60000 })
  await page.waitForFunction(() => !document.querySelector('[aria-label="Reference comparison"] [role="status"]'), null, { timeout: 120000 })
  await page.evaluate(() => document.fonts.ready)
  await page.waitForTimeout(1000)
  await page.screenshot({ path: '../docs/playback-preview.png' })
  console.log(`captured step ${step} of the selected run from ${url}`)
} finally { await browser.close() }
