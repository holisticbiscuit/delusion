// Validates the repo: manifests parse, skill frontmatter and required sections exist.
import { readFileSync, existsSync } from 'node:fs'
import { execFileSync } from 'node:child_process'
import { fileURLToPath } from 'node:url'

process.chdir(fileURLToPath(new URL('..', import.meta.url))) // run from any cwd

const fail = []
const need = (cond, msg) => { if (!cond) fail.push(msg) }
const json = p => { try { return JSON.parse(readFileSync(p, 'utf8')) } catch (e) { fail.push(`${p}: ${e.message}`) } }

const plugin = json('.claude-plugin/plugin.json')
need(plugin?.name === 'delusion', 'plugin.json name must be "delusion"')
need(/^\d+\.\d+\.\d+$/.test(plugin?.version ?? ''), 'plugin.json needs semver version')

const market = json('.claude-plugin/marketplace.json')
need(market?.plugins?.[0]?.name === 'delusion' && market.plugins[0].source === './', 'marketplace.json must list delusion with source "./"')

const skillPath = 'skills/delusion/SKILL.md'
need(existsSync(skillPath), `${skillPath} missing`)
if (existsSync(skillPath)) {
  const s = readFileSync(skillPath, 'utf8').replace(/\r\n/g, '\n') // Windows clones get CRLF
  const fm = s.match(/^---\n([\s\S]*?)\n---/)?.[1] ?? ''
  need(/^name: delusion$/m.test(fm), 'frontmatter name: delusion')
  need(/^description:/m.test(fm), 'frontmatter description')
  need(!/disable-model-invocation/.test(fm), 'auto-invoke must stay enabled')
  for (const h of ['Announce', 'Inflate', 'Show the target', 'Work', 'Hard limits', 'Stop', 'Report'])
    need(new RegExp(`^## \\d+\\. ${h}`, 'm').test(s), `section "${h}" missing`)
  need(s.includes('Using /delusion'), 'auto-invoke announcement missing')
  need(/3 attempts in a row/.test(s), 'stop rule count missing')
  for (const k of ['Lens:', 'Reference:', '| Guard |', '~/.delusion/wins.md', 'Judge blind'])
    need(s.includes(k), `v1.9 element "${k}" missing`)
}
for (const f of ['README.md', 'LICENSE', 'assets/cover.png', 'skills/delusion/references/lenses.md', 'skills/delusion/references/race.md']) need(existsSync(f), `${f} missing`)

// every non-Claude adapter must be regenerated from SKILL.md + plugin.json
try { execFileSync(process.execPath, ['scripts/build-adapters.mjs', '--check'], { stdio: 'pipe' }) }
catch (e) { fail.push(String(e.stderr || e.message).trim()) }

if (fail.length) { console.error(fail.map(f => `FAIL ${f}`).join('\n')); process.exit(1) }
console.log('OK')
