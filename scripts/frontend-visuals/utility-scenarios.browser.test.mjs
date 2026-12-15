import assert from 'node:assert/strict'
import { after, before, test } from 'node:test'
import { createRequire } from 'node:module'
import path from 'node:path'
import { runUtilityScenario } from './utility-scenarios.mjs'

// Use the isolated frontend's locked Playwright, as the capture runner does.
if (!process.env.DUMB_DOCS_FRONTEND_ROOT) throw new Error('Set DUMB_DOCS_FRONTEND_ROOT to the isolated frontend source')
const requireFrontend = createRequire(path.resolve(process.env.DUMB_DOCS_FRONTEND_ROOT, 'package.json'))
const { chromium } = requireFrontend('playwright')
let browser
before(async () => { browser = await chromium.launch({ headless: true }) })
after(async () => { await browser?.close() })

async function review(t, { title, inside = true, outside = false }) {
  const page = await browser.newPage()
  t.after(() => page.close())
  page.setDefaultTimeout(500)
  const evidence = '<p>Fresh installation: the backend must verify that no existing library data will be replaced.</p>'
  await page.setContent(`
    <h1>InfiniDysk</h1>
    <button onclick="document.querySelector('[role=dialog]').hidden = false">InfiniDysk 2 migration</button>
    ${outside ? evidence : ''}
    <section role="dialog" aria-labelledby="panel-title" hidden>
      <h2 id="panel-title">${title}</h2>
      ${inside ? evidence : ''}
    </section>`)
  return runUtilityScenario({ page, scenario: { id: 'infinidysk-v2-install' }, ui: {
    serviceReady: page => page.getByRole('heading', { name: 'InfiniDysk', exact: true }).waitFor(),
    serviceTool: (page, name) => page.getByRole('button', { name, exact: true }).click(),
  } })
}

for (const title of ['InfiniDysk 2 migration', 'InfiniDysk 2 installation']) {
  test('fresh-install review recognizes the exact panel title: ' + title, async t => {
    await review(t, { title })
  })
}

test('an unrelated dialog cannot satisfy the installation review', async t => {
  await assert.rejects(review(t, { title: 'InfiniDysk 2 installation recovery' }), /Timeout/)
})

test('a migration panel without fresh-install evidence remains blocked', async t => {
  await assert.rejects(review(t, { title: 'InfiniDysk 2 migration', inside: false }), /Timeout/)
})

test('fresh-install evidence outside the panel cannot satisfy the review', async t => {
  await assert.rejects(review(t, { title: 'InfiniDysk 2 installation', inside: false, outside: true }), /Timeout/)
})
