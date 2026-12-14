// Generates every non-Claude adapter from skills/delusion/SKILL.md and .claude-plugin/plugin.json.
// Run after editing either: `node scripts/build-adapters.mjs`. `--check` fails if any copy is stale.
import { readFileSync, writeFileSync, mkdirSync, existsSync } from 'node:fs'
import { dirname } from 'node:path'
import { fileURLToPath } from 'node:url'

process.chdir(fileURLToPath(new URL('..', import.meta.url)))

const base = JSON.parse(readFileSync('.claude-plugin/plugin.json', 'utf8'))
const skill = readFileSync('skills/delusion/SKILL.md', 'utf8').replace(/\r\n/g, '\n')
const body = skill.replace(/^---\n[\s\S]*?\n---\n+/, '').replace(/^# Delusion\n+/, '')

const REPO = 'https://github.com/holisticbiscuit/delusion'
const DESC = 'Inflates your goal into an absurd, measurable target, works until it gets there or proves a real wall, and reports honestly.'
const TRIGGERS = '"100x", "go big", "as fast as possible", "as good as possible", "insanely fast", "insanely good", "max effort", "world-class", "best possible"'
const meta = {
  name: 'delusion',
  version: base.version,
  description: DESC,
  author: base.author,
  homepage: REPO,
  repository: REPO,
  license: 'MIT',
  keywords: ['prompting', 'performance', 'ambition', 'productivity'],
}

// Rules files are loaded on every prompt by their hosts, so they gate themselves.
const rule = `# /delusion (on demand)

Use these instructions only when the user types /delusion, or clearly signals
maximum ambition: ${TRIGGERS}. For every other request, ignore this file.

${body}`
const command = arg => `The user ran /delusion. Task: ${arg}

Follow these instructions for that task.

${body}`

const json = o => JSON.stringify(o, null, 2) + '\n'
const files = {
  'AGENTS.md': rule,
  '.agents/rules/delusion.md': rule,
  '.github/copilot-instructions.md': rule,
  '.clinerules/delusion.md': rule,
  '.windsurf/rules/delusion.md': rule,
  '.qoder/rules/delusion.md': rule,
  '.kiro/steering/delusion.md': `---\ntitle: /delusion (on demand)\ninclusion: always\n---\n\n${rule}`,
  '.cursor/rules/delusion.mdc': `---\ndescription: /delusion. Use when the user types /delusion or asks for maximum ambition (${TRIGGERS}).\nglobs:\nalwaysApply: false\n---\n\n${rule}`,
  '.opencode/command/delusion.md': `---\ndescription: Inflate the goal into an absurd, measurable target, then report honestly\n---\n\n${command('$ARGUMENTS')}`,
  'commands/delusion.toml': `description = "Inflate the goal into an absurd, measurable target, then report honestly"\nprompt = '''\n${command('{{args}}')}'''\n`,
  'gemini-extension.json': json({ name: 'delusion', version: base.version, description: DESC }),
  'skills/plugin.json': json({ name: 'delusion', description: DESC, skills: '.' }),
  '.codex-plugin/plugin.json': json({
    ...meta,
    skills: './skills/',
    interface: {
      displayName: 'Delusion',
      shortDescription: 'Ask for 10x. Land 100x.',
      longDescription: DESC,
      developerName: base.author.name,
      category: 'Productivity',
      capabilities: ['Instructions'],
      websiteURL: REPO,
      defaultPrompt: ['Make this function 10x faster.', 'Go big on this task.', 'Make this as good as possible.'],
      brandColor: '#0C0C0C',
    },
  }),
  '.agents/plugins/marketplace.json': json({
    name: 'delusion',
    interface: { displayName: 'Delusion' },
    plugins: [{
      name: 'delusion',
      source: { source: 'url', url: `${REPO}.git`, ref: 'main' },
      policy: { installation: 'AVAILABLE', authentication: 'ON_INSTALL' },
      category: 'Productivity',
    }],
  }),
  '.github/plugin/plugin.json': json({ ...meta, skills: 'skills/' }),
  '.github/plugin/marketplace.json': json({
    name: 'delusion',
    description: 'Ask for 10x. Land 100x.',
    owner: base.author,
    plugins: [{ name: 'delusion', description: DESC, source: './', category: 'productivity', skills: 'skills/' }],
  }),
  '.devin-plugin/plugin.json': json(meta),
  '.qoder-plugin/plugin.json': json({ ...meta, skills: './skills/' }),
  '.kimi-plugin/plugin.json': json({
    name: 'delusion', description: DESC, author: base.author, homepage: REPO, license: 'MIT',
    interface: { displayName: 'Delusion', shortDescription: 'Ask for 10x. Land 100x.' },
    skills: './skills/',
  }),
  '.grok-plugin/marketplace.json': json({
    name: 'delusion',
    description: 'Ask for 10x. Land 100x.',
    owner: base.author,
    plugins: [{ name: 'delusion', description: DESC, source: './skills', category: 'productivity' }],
  }),
}

const check = process.argv.includes('--check')
const stale = []
for (const [path, text] of Object.entries(files)) {
  const cur = existsSync(path) ? readFileSync(path, 'utf8').replace(/\r\n/g, '\n') : null
  if (cur === text) continue
  if (check) { stale.push(path); continue }
  mkdirSync(dirname(path), { recursive: true })
  writeFileSync(path, text)
  console.log(`wrote ${path}`)
}
if (stale.length) { console.error(stale.map(p => `STALE ${p}`).join('\n') + '\nRun: node scripts/build-adapters.mjs'); process.exit(1) }
if (check) console.log(`adapters in sync (${Object.keys(files).length} files)`)
