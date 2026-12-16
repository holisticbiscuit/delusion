// Web lens checker: renders a page in a real browser at phone and desktop widths and prints JSON.
// Usage: node web_check.mjs <file.html|url> [--cta "Get Tidepool"] [--facts facts.txt] [--shots outdir]
// Needs the `playwright` package where you run it (npm i playwright; PLAYWRIGHT_SKIP_BROWSER_DOWNLOAD=1 is fine
// when Edge or Chrome is installed) and, optionally, `axe-core` for accessibility rules.
// Axes: overflow_375 (horizontal scroll at 375 px), cta_above_fold_{375,1280}, cta_keyboard (Tab reaches it),
// axe_serious (critical + serious axe violations), axe_contrast (contrast failures), failed_requests,
// external_requests, facts_missing (lines of facts.txt not found in the page text), bytes.
import { createRequire } from 'node:module'
import { existsSync, readFileSync, statSync, mkdirSync } from 'node:fs'
import { resolve, join } from 'node:path'
import { pathToFileURL, fileURLToPath } from 'node:url'

const args = process.argv.slice(2)
const opt = k => { const i = args.indexOf(k); return i >= 0 ? args[i + 1] : undefined }
const target = args[0]
if (!target) { console.error('usage: node web_check.mjs <file.html|url> [--cta text] [--facts file] [--shots dir]'); process.exit(2) }
const want = name => {
  for (const base of [process.cwd(), fileURLToPath(import.meta.url)]) {
    try { return createRequire(join(base, 'x.js'))(name) } catch {}
  }
  return null
}
const pw = want('playwright')
if (!pw) { console.error('playwright not found: run `npm i playwright` in this folder'); process.exit(2) }
const axePath = (() => { try { return createRequire(join(process.cwd(), 'x.js')).resolve('axe-core/axe.min.js') } catch { return null } })()

const url = /^https?:/.test(target) ? target : pathToFileURL(resolve(target)).href
const cta = (opt('--cta') || '').toLowerCase()
const facts = opt('--facts') ? readFileSync(opt('--facts'), 'utf8').split('\n').map(s => s.trim()).filter(Boolean) : []
const shots = opt('--shots')
if (shots) mkdirSync(shots, { recursive: true })

let browser
for (const o of [{}, { channel: 'msedge' }, { channel: 'chrome' }]) {
  try { browser = await pw.chromium.launch(o); break } catch {}
}
if (!browser) { console.error('no Chromium, Edge or Chrome found'); process.exit(2) }

const out = { url, bytes: /^https?:/.test(target) ? null : statSync(target).size }
let failed = 0, external = 0
for (const w of [375, 1280]) {
  const page = await browser.newPage({ viewport: { width: w, height: w === 375 ? 740 : 800 } })
  page.on('requestfailed', () => failed++)
  page.on('request', r => { if (!/^(file|data|about|blob):/.test(r.url()) && r.url() !== url) external++ })
  await page.goto(url, { waitUntil: 'load' })
  const m = await page.evaluate(cta => {
    const vis = el => { const r = el.getBoundingClientRect(), s = getComputedStyle(el); return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && s.display !== 'none' }
    const all = [...document.querySelectorAll('a,button,[role=button],input[type=submit]')]
    const hits = cta ? all.filter(e => e.innerText.toLowerCase().includes(cta) || (e.value || '').toLowerCase().includes(cta)).filter(vis) : []
    const firstTop = hits.length ? Math.min(...hits.map(e => e.getBoundingClientRect().top)) : Infinity
    return {
      overflow: document.documentElement.scrollWidth > window.innerWidth + 1,
      cta_found: hits.length > 0,
      cta_above_fold: firstTop < window.innerHeight,
      text: document.body.innerText.replace(/\s+/g, ' ').toLowerCase(),
    }
  }, cta)
  out[`overflow_${w}`] = m.overflow
  if (cta) out[`cta_above_fold_${w}`] = m.cta_above_fold
  if (w === 375) {
    out.facts_missing = facts.filter(f => !m.text.includes(f.toLowerCase().replace(/\s+/g, ' ')))
    if (cta) {
      let reached = false
      for (let i = 0; i < 60 && !reached; i++) {
        await page.keyboard.press('Tab')
        reached = await page.evaluate(cta => {
          const e = document.activeElement
          return !!e && e !== document.body && ((e.innerText || '').toLowerCase().includes(cta) || (e.value || '').toLowerCase().includes(cta))
        }, cta)
      }
      out.cta_keyboard = reached
    }
    if (axePath) {
      await page.addScriptTag({ path: axePath })
      const v = await page.evaluate(async () => (await window.axe.run()).violations.map(x => ({ id: x.id, impact: x.impact, n: x.nodes.length })))
      out.axe_serious = v.filter(x => x.impact === 'critical' || x.impact === 'serious').reduce((a, x) => a + x.n, 0)
      out.axe_contrast = v.filter(x => x.id === 'color-contrast').reduce((a, x) => a + x.n, 0)
      out.axe_rules = v.map(x => `${x.id}:${x.impact}:${x.n}`)
    }
  }
  if (shots) await page.screenshot({ path: join(shots, `w${w}.png`), fullPage: true })
  await page.close()
}
out.failed_requests = failed
out.external_requests = external
await browser.close()
console.log(JSON.stringify(out))
