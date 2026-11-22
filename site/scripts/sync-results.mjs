// Runs before `npm run dev` and `npm run build`: copies the results into the site and
// fails the build if summary.json is missing or a cell does not hold the requested rows.
import { copyFileSync, existsSync, mkdirSync, readFileSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'

const site = join(dirname(fileURLToPath(import.meta.url)), '..')
const root = join(site, '..')
const src = join(root, 'results', 'summary.json')
if (!existsSync(src)) throw new Error(`missing ${src}: run PYTHONPATH=src uv run python -m irw_rt.summarize`)
const s = JSON.parse(readFileSync(src, 'utf8'))
for (const key of ['meta', 'tables', 'headline', 'curves', 'diffs', 'sentences', 'subset_check']) {
  if (!(key in s)) throw new Error(`summary.json: key "${key}" is missing`)
}
for (const c of s.curves) {
  if (c.ran && c.n_rows !== s.meta.rows_per_table) {
    throw new Error(`summary.json curves: ${c.table} ${c.method} k=${c.k} has n_rows ${c.n_rows}, expected ${s.meta.rows_per_table}`)
  }
}
mkdirSync(join(site, 'src', 'data'), { recursive: true })
copyFileSync(src, join(site, 'src', 'data', 'summary.json'))
for (const paper of ['a4', 'letter']) {
  const pdf = join(root, 'note', 'out', `note-${paper}.pdf`)
  if (existsSync(pdf)) copyFileSync(pdf, join(site, 'public', `note-${paper}.pdf`))
  else console.warn(`warning: ${pdf} not built yet; the header links to it`)
}
console.log(`synced summary.json (${s.meta.cells_ran} of ${s.meta.cells_total} RT-J cells)`)
