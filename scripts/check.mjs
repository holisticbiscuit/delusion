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
  for (const h of ['Announce', 'Find the task', 'Inflate', 'Show the target', 'Work', 'Hard limits', 'Stop', 'Report'])
    need(new RegExp(`^## \\d+\\. ${h}`, 'm').test(s), `section "${h}" missing`)
  need(s.includes('Using /delusion'), 'auto-invoke announcement missing')
  need(/3 attempts in a row/.test(s), 'stop rule count missing')
  for (const k of ['Lens:', 'Reference:', 'Tier:', 'Reading:', 'Guards:', 'Budget:', '| Guard |', '| Steps |', '| Frontier |',
    '| Cause |', '| Real conditions |', 'wins.py', 'judge.py', 'kit.py bank', 'Red team', 'Ablate', 'bank it', 'a tie is not a win',
    'references/wrap.md', 'Host:', '| Worse |', '| Host |', 'Score:', 'kit.py state', 'judge.py user', '--runner2',
    'kit.py doctor', 'kit.py lock', 'Ladder:', 'Pre-mortem:', '/delusion stop', '/delusion plan', 'Skipped:', '| Plain best effort |'])
    need(s.includes(k), `v2 element "${k}" missing`)
  const proof = readFileSync('skills/delusion/references/proof.md', 'utf8')
  for (const k of ['plain best effort', 'judge.py pair', 'judge.py redteam', 'judge.py critic', 'Ablate', 'wins.py taste', 'kit.py degrade', '## Measuring'])
    need(proof.includes(k), `proof.md tournament step "${k}" missing`)
  // a stale install shows in the target block: the version there must match the release
  need(s.includes(`Skill:     delusion ${plugin?.version}`), `SKILL.md target block must say "delusion ${plugin?.version}"`)
  const tag = process.env.GITHUB_REF?.match(/^refs\/tags\/v(.+)$/)?.[1]
  need(!tag || tag === plugin?.version, `tag v${tag} does not match plugin.json ${plugin?.version}`)
}
const D = 'skills/delusion/'
for (const f of ['README.md', 'LICENSE', 'assets/cover.png', ...['references/lenses.md', 'references/race.md', 'references/proof.md', 'references/wrap.md',
  'scripts/race.py', 'scripts/check_report.py', 'scripts/kit.py', 'scripts/wins.py', 'scripts/judge.py', 'scripts/promptlab.py',
  'checkers/web_check.mjs', 'checkers/dsp_check.py', 'checkers/reader_quiz.py'].map(f => D + f)]) need(existsSync(f), `${f} missing`)

// every non-Claude adapter must be regenerated from SKILL.md + plugin.json
try { execFileSync(process.execPath, ['scripts/build-adapters.mjs', '--check'], { stdio: 'pipe' }) }
catch (e) { fail.push(String(e.stderr || e.message).trim()) }

if (fail.length) { console.error(fail.map(f => `FAIL ${f}`).join('\n')); process.exit(1) }
console.log('OK')
