import { useEffect, useState } from 'react'
import { DiffPanels, HistoryPanels, Legend } from '@/components/history-chart'
import { CopyButton } from '@/components/evil-buttons/copy-button'
import { TextHighlighter } from '@/components/fancy/text/text-highlighter'
import { Callout } from '@/components/kit/callout'
import { Figure } from '@/components/kit/figure'
import { FootnoteRef, type Note, NoteList } from '@/components/kit/footnotes'
import { Formula } from '@/components/kit/math'
import { PageHeader } from '@/components/kit/page-header'
import { TitleBlock } from '@/components/kit/title-block'
import { Toc, type TocItem } from '@/components/kit/toc'
import { FluidTabsList, FluidToggleGroup } from '@/components/sona/fluid-tabs'
import { SchematicKey, SplitSchematic } from '@/components/split-schematic'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table'
import { Tabs, TabsContent } from '@/components/ui/tabs'
import { fmt, fmtDiff, fmtInterval, int, longDate, share } from '@/lib/format'
import {
  curve,
  diffs,
  headline,
  METHOD_LABEL,
  METHOD_ORDER,
  METRIC_LABEL,
  type MethodId,
  type MetricId,
  summary as s,
  type TableInfo,
} from '@/lib/results'
import { tex, texBlock } from '@/lib/tex'

const SECTIONS: TocItem[] = [
  { id: 'results', title: 'Results with the full history' },
  { id: 'history', title: 'How results change with history' },
  { id: 'setup', title: 'Setup' },
  { id: 'hidden', title: 'How held-out responses are hidden' },
  { id: 'limits', title: 'What this does not show' },
  { id: 'reproduce', title: 'How to reproduce' },
  { id: 'notes', title: 'Notes and sources' },
]

const NOTES: Record<string, Note> = {
  irw: {
    id: 'irw',
    text: (
      <>
        Domingue, B. W., et al. (2025). An introduction to the Item Response Warehouse (IRW): a resource for enhancing data usage in psychometrics.{' '}
        <i>Behavior Research Methods</i>. <a href="https://doi.org/10.3758/s13428-025-02796-y">doi:10.3758/s13428-025-02796-y</a>. Tables:{' '}
        {s.tables.map((t, i) => (
          <span key={t.id}>
            {i === 0 ? t.name : t.name.toLowerCase()} ({t.licence}, <a href={t.source_url}>{t.source_label}</a>)
            {i < s.tables.length - 1 ? '; ' : ''}
          </span>
        ))}
        , from <a href="https://itemresponsewarehouse.org">itemresponsewarehouse.org</a>.
      </>
    ),
  },
  rtj: {
    id: 'rtj',
    text: (
      <>
        Ranjan, R., Kothapalli, V., Agarwal, H., Kanatsoulis, C. I., et al. (2026). RT-J: large-scale pretraining of relational transformers for context-efficient predictions.{' '}
        <a href="https://arxiv.org/abs/2610.17867">arXiv:2610.17867</a>. Code: the{' '}
        <code className="font-mono text-[0.85em]">relational-transformer</code> package 1.11.0 (
        <a href="https://github.com/stanford-star/relational-transformer">github.com/stanford-star/relational-transformer</a>); checkpoint{' '}
        <a href="https://huggingface.co/stanford-star/rt-j">huggingface.co/stanford-star/rt-j</a> at revision{' '}
        <code className="font-mono text-[0.85em]">{s.meta.rt_revision.slice(0, 7)}</code>.
      </>
    ),
  },
  rt: {
    id: 'rt',
    text: (
      <>
        Ranjan, R., Hudovernik, V., Znidar, M., Kanatsoulis, C. I., et al. (2026). Relational Transformer: toward zero-shot
        foundation models for relational data. ICLR 2026.{' '}
        <a href="https://doi.org/10.48550/arxiv.2510.06377">doi:10.48550/arxiv.2510.06377</a>
      </>
    ),
  },
  rasch: {
    id: 'rasch',
    text: (
      <>
        Rasch, G. (1960). <i>Probabilistic models for some intelligence and attainment tests</i>. Danish Institute for
        Educational Research. Birnbaum, A. (1968). Some latent trait models and their use in inferring an examinee's
        ability. In Lord, F. M., and Novick, M. R., <i>Statistical theories of mental test scores</i>. Addison-Wesley.
      </>
    ),
  },
  boot: {
    id: 'boot',
    text: (
      <>
        Efron, B., and Tibshirani, R. J. (1993). <i>An introduction to the bootstrap</i>. Chapman and Hall.{' '}
        <a href="https://doi.org/10.1201/9780429246593">doi:10.1201/9780429246593</a>
      </>
    ),
  },
}
const NOTE_ORDER = [NOTES.irw, NOTES.rtj, NOTES.rt, NOTES.rasch, NOTES.boot]
const noteNo = (id: string) => NOTE_ORDER.findIndex((n) => n.id === id) + 1
const Ref = ({ id }: { id: keyof typeof NOTES }) => <FootnoteRef n={noteNo(id)} note={NOTES[id]} />

const CITATION = `Gorislavets, M., and Mukh, K. (${s.meta.date.slice(0, 4)}). Relational Transformer on item-response tables: held-out person-item responses on three Item Response Warehouse tables. ${longDate(s.meta.date)}.`
const COMMANDS = `scripts/download.sh                 # the three IRW tables, checked by SHA-256
scripts/run_all.sh                  # split, baselines, RT-J (resumable), summary, figures
uv run pytest -q                    # split, database, metric and baseline tests`

const METRICS: MetricId[] = ['auc', 'logloss', 'accuracy']
type View = 'chart' | 'table'

function useMetric(): [MetricId, (m: MetricId) => void] {
  const read = (): MetricId => {
    if (typeof window === 'undefined') return 'auc'
    const q = new URLSearchParams(window.location.search).get('metric')
    return q === 'logloss' || q === 'accuracy' ? q : 'auc'
  }
  const [metric, setMetric] = useState<MetricId>(read)
  useEffect(() => {
    const url = new URL(window.location.href)
    if (metric === 'auc') url.searchParams.delete('metric')
    else url.searchParams.set('metric', metric)
    window.history.replaceState(null, '', url)
  }, [metric])
  return [metric, setMetric]
}

const tableFacts = (t: TableInfo) => `${int(t.persons)} persons, ${t.items} items, ${share(t.share_1)} of responses are 1`

function Cell({ v, metric, constant }: { v?: { value: number; lo: number; hi: number }; metric: MetricId; constant?: boolean }) {
  if (!v) return <span className="text-ink-3">not run</span>
  return (
    <>
      <span className="block text-foreground">{fmt(v.value, metric)}</span>
      <span className="block text-[11px] text-ink-3 sm:text-xs">{constant ? 'constant' : fmtInterval(v.lo, v.hi, metric)}</span>
    </>
  )
}

function Table1() {
  return (
    <Table className="nums font-sans" regionLabel="Table 1, scrolls sideways">
      <TableHeader>
        <TableRow>
          <TableHead className="px-1.5 sm:w-[40%] sm:px-3">Method</TableHead>
          {METRICS.map((m) => (
            <TableHead key={m} className="px-1.5 text-right sm:px-3">
              {METRIC_LABEL[m]}
            </TableHead>
          ))}
        </TableRow>
      </TableHeader>
      {s.tables.map((t, gi) => (
        // Three blocks, one per data table: a toned label row, then the methods on white. No row zebra, so the
        // group label is the only tone; RT-J, the model under test, is set semibold.
        <tbody key={t.id}>
          {gi > 0 ? (
            <tr aria-hidden>
              <td colSpan={4} className="h-4 p-0" />
            </tr>
          ) : null}
          <tr className="bg-band">
            <th scope="colgroup" colSpan={4} className="rounded-md px-3 py-2.5 text-left font-normal whitespace-normal">
              <span className="font-semibold text-foreground">{t.name}</span>
              <span className="ml-2 text-ink-3">{tableFacts(t)}</span>
            </th>
          </tr>
          {METHOD_ORDER.map((m) => {
            const h = headline(t.id, m)
            const rt = m === 'rt'
            return (
              <TableRow key={m} className={rt ? 'font-semibold' : undefined}>
                <TableCell className="px-1.5 align-top whitespace-normal text-foreground sm:px-3">{METHOD_LABEL[m]}</TableCell>
                {METRICS.map((metric) => (
                  <TableCell key={metric} className="px-1.5 text-right align-top sm:px-3">
                    <Cell v={h?.[metric]} metric={metric} constant={m === 'global' && metric === 'auc'} />
                  </TableCell>
                ))}
              </TableRow>
            )
          })}
        </tbody>
      ))}
    </Table>
  )
}

function HistoryTable({ metric }: { metric: MetricId }) {
  const methods: MethodId[] = METHOD_ORDER
  return (
    <div className="space-y-8">
      {s.tables.map((t) => (
        <Table key={t.id} className="nums font-sans" regionLabel={`${t.name}: ${METRIC_LABEL[metric]} by k, scrolls sideways`}>
          <caption className="mb-2 caption-top text-left text-sm text-ink-2">
            <span className="font-semibold text-foreground">{t.name}</span>, {METRIC_LABEL[metric]} by observed responses per person
          </caption>
          <TableHeader>
            <TableRow>
              <TableHead>
                <Formula expr={tex`k`} />
              </TableHead>
              {methods.map((m) => (
                <TableHead key={m} className="text-right whitespace-nowrap">
                  {METHOD_LABEL[m]}
                </TableHead>
              ))}
              <TableHead className="text-right whitespace-nowrap">{metric === 'logloss' ? '2PL minus RT-J' : 'RT-J minus 2PL'}</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {t.rungs.map((k, i) => {
              const d = diffs(t.id, metric).find((p) => p.k === k)
              return (
                <TableRow key={k} className={i % 2 ? 'bg-zebra' : undefined}>
                  <TableCell className="align-top text-foreground">{k === t.pool ? `${k} (full)` : k}</TableCell>
                  {methods.map((m) => {
                    const c = curve(t.id, m, metric).find((p) => p.k === k)
                    const v = c?.ran && c.value !== null ? { value: c.value, lo: c.lo!, hi: c.hi! } : undefined
                    return (
                      <TableCell key={m} className="text-right align-top whitespace-nowrap">
                        <Cell v={v} metric={metric} constant={m === 'global' && metric === 'auc'} />
                      </TableCell>
                    )
                  })}
                  <TableCell className="text-right align-top whitespace-nowrap">
                    {d ? (
                      <>
                        <span className="block text-foreground">{fmtDiff(d.value, metric)}</span>
                        <span className="block text-xs text-ink-3">{fmtInterval(d.lo, d.hi, metric, true)}</span>
                      </>
                    ) : (
                      <span className="text-ink-3">not run</span>
                    )}
                  </TableCell>
                </TableRow>
              )
            })}
          </TableBody>
        </Table>
      ))}
    </div>
  )
}

function directionSentence(metric: MetricId): string {
  const parts = s.tables.map((t) => {
    const d = diffs(t.id, metric).find((p) => p.k === t.pool)
    if (!d) return null
    const where = d.hi < 0 ? 'below zero' : d.lo > 0 ? 'above zero' : 'across zero'
    return `${t.name.toLowerCase()}, ${where}`
  })
  if (parts.some((p) => p === null)) return ''
  return `At the full history the paired interval of the difference lies: ${parts.join('; ')}.`
}

function SubsetTable() {
  return (
    <Table className="nums font-sans" regionLabel="Subset check, scrolls sideways">
      <caption className="mb-2 caption-top text-left text-sm text-ink-2">
        AUC at the full history: the 480 scored rows against all held-out rows, split seed {s.split.seed}, and the range
        over {s.split.baseline_seeds} split seeds
      </caption>
      <TableHeader>
        <TableRow>
          <TableHead>Table</TableHead>
          <TableHead>Method</TableHead>
          <TableHead className="text-right">480 rows</TableHead>
          <TableHead className="text-right">All held-out rows</TableHead>
          <TableHead className="text-right">Range over seeds</TableHead>
        </TableRow>
      </TableHeader>
      {/* One tone per data table (both rows), not the kit's row zebra. */}
      <tbody>
        {s.subset_check
          .filter((r) => r.metric === 'auc')
          .map((r, i) => {
            const t = s.tables.find((x) => x.id === r.table)!
            return (
              <TableRow key={`${r.table}-${r.method}`} className={Math.floor(i / 2) % 2 ? 'bg-zebra' : undefined}>
                <TableCell className="text-foreground">{i % 2 === 0 ? t.name : ''}</TableCell>
                <TableCell>{METHOD_LABEL[r.method]}</TableCell>
                <TableCell className="text-right">{fmt(r.subset_value, 'auc')}</TableCell>
                <TableCell className="text-right">
                  {fmt(r.all_value, 'auc')} <span className="text-xs text-ink-3">{fmtInterval(r.all_lo, r.all_hi, 'auc')}</span>
                  <span className="block text-xs text-ink-3">{int(r.all_rows)} rows</span>
                </TableCell>
                <TableCell className="text-right">
                  {fmt(r.seed_min, 'auc')} to {fmt(r.seed_max, 'auc')}
                </TableCell>
              </TableRow>
            )
          })}
      </tbody>
    </Table>
  )
}

function Ablations() {
  const rows = s.ablations
  if (!rows.length) return <p>The context ablations have not run yet.</p>
  return (
    <ul className="nums">
      {s.tables.map((t) => {
        const r = rows.filter((a) => a.table === t.id)
        if (!r.length) return null
        return (
          <li key={t.id}>
            {t.name}, full history:{' '}
            {r.map((a, i) => (
              <span key={a.setting}>
                {a.setting}, AUC {fmt(a.auc.value, 'auc')} {fmtInterval(a.auc.lo, a.auc.hi, 'auc')}
                {i < r.length - 1 ? '; ' : '.'}
              </span>
            ))}
          </li>
        )
      })}
    </ul>
  )
}

export default function App() {
  const [metric, setMetric] = useMetric()
  const [view, setView] = useState<View>('chart')
  const t0 = s.tables
  const pct = (v: number) => `${Math.round(v * 100)}%`
  const leak = s.checks.leakage_check
  const pytest = s.checks.pytest
  const bf16 = s.checks.bf16_check
  const majority = s.tables.map((t) => headline(t.id, 'global')?.accuracy.value)

  return (
    <div className="min-h-dvh print:min-h-0">
      <div className="relative">
        <div aria-hidden className="bg-dots bg-dots-fade absolute inset-x-0 top-0 h-[36rem] print:hidden" />
        <div className="relative">
          <PageHeader
            links={[
              { href: './index.html', label: 'Results', current: true },
              { href: './note-a4.pdf', label: 'Write-up (A4 PDF)', short: 'A4 PDF' },
              { href: './note-letter.pdf', label: 'Write-up (Letter PDF)', short: 'Letter PDF' },
            ]}
          />
          <div className="mx-auto max-w-6xl px-4 pt-2 sm:px-8 sm:pt-6 xl:grid xl:grid-cols-[12rem_minmax(0,1fr)] xl:gap-12">
            <div className="xl:col-start-2">
              <TitleBlock
                kind="Experiment"
                title={
                  <>
                    Relational Transformer on <span className="whitespace-nowrap">item-response</span> tables
                  </>
                }
                lede={
                  <>
                    <TextHighlighter>{s.sentences.result}</TextHighlighter> {s.sentences.context}
                  </>
                }
                rows={[
                  { label: 'Prepared by', value: 'Milan Gorislavets and Kamilya Mukh' },
                  { label: 'Date', value: longDate(s.meta.date) },
                  {
                    label: 'Data',
                    value: (
                      <>
                        Three tables from the Item Response Warehouse
                        <Ref id="irw" />
                      </>
                    ),
                  },
                  {
                    label: 'Model',
                    value: (
                      <>
                        RT-J, zero-shot, checkpoint <code className="font-mono text-[0.85em] whitespace-nowrap">stanford-star/rt-j</code> at{' '}
                        <code className="font-mono text-[0.85em]">{s.meta.rt_revision.slice(0, 7)}</code>, context{' '}
                        {int(s.meta.context)} cells, CPU
                        <Ref id="rtj" />
                      </>
                    ),
                  },
                  { label: 'Baselines', value: 'Global rate, item mean, person mean, item and person means, 1PL and 2PL IRT' },
                  { label: 'Code', value: <a className="underline underline-offset-2" href="https://github.com/themilan1337/rt-item-responses">github.com/themilan1337/rt-item-responses</a> },
                  { label: 'Status', value: s.sentences.status },
                ]}
              />
            </div>
          </div>
        </div>
      </div>

      <div className="mx-auto max-w-6xl px-4 pt-12 pb-10 sm:px-8 print:pt-6 print:pb-0 xl:grid xl:grid-cols-[12rem_minmax(0,1fr)] xl:gap-12">
        <Toc items={SECTIONS} />

        <main className="mt-6 min-w-0 xl:mt-0">
          <section id="results" aria-labelledby="results-title" className="scroll-mt-6">
            <h2 id="results-title" className="h2-kit">
              Results with each person's full history
            </h2>
            <p className="mt-2 max-w-[68ch] text-lg text-ink-2">
              {s.meta.rows_per_table} held-out responses per table: {s.split.rt_rows_per_person} from each of{' '}
              {s.meta.persons_in_subset} evaluation persons, the same rows for every method.
            </p>
            <div className="mt-6">
              <Table1 />
              <p className="mt-3 max-w-[70ch] font-sans text-sm text-ink-2">
                <span className="font-semibold text-foreground">Table 1.</span> Held-out responses with each person's full
                history ({t0.map((t) => t.pool).join(', ')} observed responses). {s.meta.rows_per_table} rows per table, the
                same for every method. AUC and accuracy: higher is better; log loss: lower is better. Brackets: 95%
                percentile bootstrap intervals over the {s.meta.persons_in_subset} evaluation persons ({int(s.meta.n_boot)}{' '}
                resamples). Accuracy at threshold 0.5; the global rate's accuracy is the share of the majority answer on these
                rows ({majority.map((v) => (v === undefined ? 'not run' : fmt(v, 'accuracy'))).join(', ')}).
              </p>
              {s.sentences.calibration ? (
                <p className="mt-6 max-w-[68ch] text-lg text-ink-2">{s.sentences.calibration}</p>
              ) : null}
            </div>
          </section>

          <section id="history" aria-labelledby="history-title" className="mt-20 scroll-mt-6">
            <h2 id="history-title" className="h2-kit">
              How results change with response history
            </h2>
            <p className="mt-2 max-w-[68ch] text-lg text-ink-2">{s.sentences.rt_change}</p>
            <p className="mt-3 max-w-[68ch] text-lg text-ink-2">{s.sentences.trend}</p>

            <div className="shadow-sheet mt-6 overflow-hidden rounded-xl bg-card">
              <p className="hidden px-6 pt-4 text-sm text-ink-2 print:block">Shown for {METRIC_LABEL[metric]}.</p>
              <div className="shadow-tray flex flex-wrap items-center gap-x-4 gap-y-2 bg-tray px-5 py-4 sm:px-7 print:hidden">
                <span id="metric-label" className="font-sans text-sm font-medium">
                  Metric
                </span>
                <FluidToggleGroup
                  aria-labelledby="metric-label"
                  value={metric}
                  onValueChange={setMetric}
                  items={METRICS.map((m) => ({ value: m, label: METRIC_LABEL[m] }))}
                />
              </div>
              <div className="px-5 pt-5 pb-6 sm:px-7">
                <Tabs value={view} onValueChange={(v) => setView(v as View)}>
                  <FluidTabsList
                    value={view}
                    aria-label="View"
                    className="print:hidden"
                    items={[
                      { value: 'chart', label: 'Chart' },
                      { value: 'table', label: 'Table' },
                    ]}
                  />
                  <TabsContent value="chart" forceMount className="pt-5 data-[state=inactive]:hidden print:block!">
                    <Legend />
                    <div className="mt-4">
                      <Figure
                        n={1}
                        framed={false}
                        caption={
                          <>
                            {METRIC_LABEL[metric]} on the same {s.meta.rows_per_table} held-out responses per table, by the
                            number of observed responses per evaluation person. Bands: 95% percentile bootstrap intervals
                            over the {s.meta.persons_in_subset} evaluation persons ({int(s.meta.n_boot)} resamples). Each
                            panel has its own vertical scale; the dotted rule marks <Formula expr={tex`k = 0`} />, no response
                            observed, and RT-J's value there is printed. Hover or focus a panel to read every method.
                          </>
                        }
                      >
                        <HistoryPanels metric={metric} />
                      </Figure>
                    </div>
                    <div className="mt-10">
                      <Figure
                        n={2}
                        framed={false}
                        caption={
                          <>
                            Difference between RT-J and the 2PL model in {metric === 'auc' ? 'AUC' : METRIC_LABEL[metric].toLowerCase()}, on the same
                            rows and the same bootstrap resamples. Above zero, RT-J is better. Bands: paired 95% percentile
                            bootstrap intervals over persons. {directionSentence(metric)}
                          </>
                        }
                      >
                        <DiffPanels metric={metric} />
                      </Figure>
                    </div>
                  </TabsContent>
                  <TabsContent value="table" forceMount className="pt-5 data-[state=inactive]:hidden print:block!">
                    <HistoryTable metric={metric} />
                  </TabsContent>
                </Tabs>
              </div>
            </div>
          </section>

          <article id="setup" className="prose-kit mt-20 scroll-mt-6">
            <h2>Setup</h2>
            <h3>Data</h3>
            <p>
              Three tables from the Item Response Warehouse
              <Ref id="irw" />, chosen because they are dichotomous after dropping missing responses, every person answered
              every scored item, and they differ in kind: two exams and one self-report scale with a low rate of 1s.
            </p>
            <ul className="nums">
              <li>Residency exam: a medical residency exam, {tableFacts(t0[0])}.</li>
              <li>
                Credentialing exam: a credentialing exam, {tableFacts(t0[1])}; each person has {t0[1].pool + s.split.held_out_per_person} scored items.
              </li>
              <li>Creative achievement: a self-report checklist of creative achievements, {tableFacts(t0[2])}.</li>
            </ul>
            <p>
              Only the person, the item and the response are used. Columns recorded with the response (the option chosen,
              response times, flags) are dropped, because they would reveal the held-out answer.
            </p>

            <h3>The split</h3>
            <p>
              Persons are shuffled with a fixed seed. {pct(s.split.calibration_share)} are calibration persons: all their
              responses are training data. For each of the other {pct(1 - s.split.calibration_share)}, the evaluation
              persons, the responses are shuffled again; the last {s.split.held_out_per_person} are held out and{' '}
              <Formula expr={tex`k`} /> of the rest are shown. The first {s.meta.persons_in_subset} evaluation persons give{' '}
              {s.split.rt_rows_per_person} held-out responses each to the {s.meta.rows_per_table} rows every method is
              scored on. The held-out pairs are the same at every <Formula expr={tex`k`} />, so the curves are paired.
            </p>

            <h3>Methods</h3>
            <p>
              Every baseline is fitted on the training responses of one <Formula expr={tex`k`} /> only. The item mean
              is <Formula expr={tex`(c_i + 1)/(n_i + 2)`} />, from the item's correct count <Formula expr={tex`c_i`} /> out
              of <Formula expr={tex`n_i`} />; the person mean is the same for a person, and the global rate when the person
              has no responses. Item and person means are combined on the logit scale,{' '}
              <Formula expr={tex`\operatorname{logit} p = \operatorname{logit} p_i + \operatorname{logit} p_p - \operatorname{logit} \bar p`} />. The two IRT
              models
              <Ref id="rasch" /> are
            </p>
            <Formula expr={texBlock`\text{1PL: } P(y_{pi} = 1) = \sigma(\theta_p - b_i), \qquad \text{2PL: } P(y_{pi} = 1) = \sigma\big(a_i(\theta_p - b_i)\big),`} />
            <p>
              fitted by maximum a posteriori with fixed priors <Formula expr={tex`\theta_p \sim N(0, 1)`} />,{' '}
              <Formula expr={tex`b_i \sim N(0, 2^2)`} /> and <Formula expr={tex`\log a_i \sim N(0, 0.5^2)`} />. An
              evaluation person's prediction averages the item curve over the posterior of{' '}
              <Formula expr={tex`\theta_p`} /> given their <Formula expr={tex`k`} /> responses, with the calibration persons'
              abilities as the prior, so with no responses it is the item's rate in the calibration population. Halving or
              doubling every prior scale changes the 2PL's AUC by at most{' '}
              {fmt(s.prior_sensitivity_max_auc_change['2pl'], 'auc')} on any table and rung.
            </p>
            <p>
              RT-J
              <Ref id="rtj" /> runs zero-shot through the package's own bring-your-own-database route. Its database has three
              tables, as suggested on 18 November: persons and items carry only their key; responses carry the person, the item and a
              time. Response values sit only in the task's training table, and the {s.meta.rows_per_table} test rows carry a
              fixed placeholder label. RelBench splits by time and these tables have no clock, so the times are synthetic:
              training responses in a random order over 1 to 9 January 2000, test rows on 11 January. The order carries no
              information.
            </p>
            <p>
              Metrics are the same code for every method: AUC (area under the ROC curve), log loss with probabilities
              clipped to <Formula expr={tex`[10^{-6}, 1 - 10^{-6}]`} />, and accuracy at 0.5. Intervals come from a cluster
              bootstrap over persons
              <Ref id="boot" />, with the same resampled persons for every method and <Formula expr={tex`k`} />.
            </p>
          </article>
          <div className="mt-6">
            <SubsetTable />
          </div>

          <section id="hidden" aria-labelledby="hidden-title" className="mt-20 scroll-mt-6">
            <h2 id="hidden-title" className="h2-kit">
              How held-out responses are hidden
            </h2>
            <div className="mt-6">
              <Figure
                n={3}
                caption={
                  <>
                    Schematic of the split, not to scale. {pct(s.split.calibration_share)} of persons are calibration persons;
                    for each of the other {pct(1 - s.split.calibration_share)}, {s.split.held_out_per_person} responses are held
                    out and <Formula expr={tex`k`} /> of the rest are shown. The held-out pairs are the same at every{' '}
                    <Formula expr={tex`k`} />.
                  </>
                }
              >
                <div tabIndex={0} role="region" aria-label="Figure 3, scrolls sideways on narrow screens" className="overflow-x-auto focus-visible:outline-2 focus-visible:outline-ring">
                  <SplitSchematic calibration={pct(s.split.calibration_share)} evaluation={pct(1 - s.split.calibration_share)} />
                </div>
                <SchematicKey k={<Formula expr={tex`k`} />} />
              </Figure>
            </div>
            <ul className="prose-kit mt-8 max-w-[68ch] space-y-2">
              <li>
                <code>tests/test_split.py</code>: no held-out (person, item) pair is in the training data at any{' '}
                <Formula expr={tex`k`} />, each evaluation person has exactly <Formula expr={tex`k`} /> training responses,
                every <Formula expr={tex`k`} /> contains the smaller ones, and the test rows are the same at every{' '}
                <Formula expr={tex`k`} />.
              </li>
              <li>
                <code>tests/test_rt_folder.py</code>: in every RT-J database the tables hold only keys and times, the
                test labels are the placeholder, the truth is kept outside the folder, and RelBench's validator reports no
                errors.
              </li>
              <li>
                <code>scripts/leakage_check.py</code>:{' '}
                {leak ? (
                  <>
                    RT-J run three times on {leak.n_rows} test rows per table at <Formula expr={tex`k = 8`} />, with the
                    placeholder, the true and permuted true labels in its test table;{' '}
                    {leak.max_abs_diff === 0
                      ? 'the three sets of predictions are identical.'
                      : `the predictions differ by at most ${leak.max_abs_diff.toPrecision(2)}.`}
                  </>
                ) : (
                  'not run yet.'
                )}
              </li>
              {s.sentences.label_sensitivity ? (
                <li>
                  <code>scripts/label_sensitivity.py</code>: {s.sentences.label_sensitivity}
                </li>
              ) : null}
              <li>
                <code>tests/test_canary.py</code>: a method handed the held-out labels scores AUC above 0.99 through the same
                metric code, and the split test catches one held-out pair copied into training, so the checks can fail.
              </li>
              <li>
                <code>tests/test_baselines.py</code>: every baseline gives identical predictions when the held-out labels are
                permuted and flipped.
              </li>
            </ul>
            <p className="mt-4 max-w-[68ch] font-sans text-sm text-ink-3">{pytest ? `Test suite: ${pytest.line}.` : ''}</p>
          </section>

          <section id="limits" aria-labelledby="limits-title" className="mt-20 scroll-mt-6">
            <h2 id="limits-title" className="h2-kit">
              What this does not show
            </h2>
            <div className="mt-6 max-w-[68ch]">
              <Callout tone="caution" title="Smaller context than the paper">
                RT-J ran with a context of {int(s.meta.context)} cells on a CPU, a quarter of the paper's default context of 8,192 cells: the
                released path needs a recent GPU, and on this machine it runs only with plain attention and fp32 weights
                {bf16 ? ` (on ${bf16.rows} rows, the checkpoint's bf16 weights moved predicted probabilities by at most ${bf16.max_abs_diff.toPrecision(2)})` : ''}.
                The original GPU path was not run. A run at 8,192 may give different numbers.
              </Callout>
            </div>
            <div className="prose-kit mt-6">
              <p>Context and order checks, one cell per table, same 480 rows:</p>
              <Ablations />
              <ul>
                <li>RT-J ran on one split seed; the baselines' spread over {s.split.baseline_seeds} seeds is in Setup.</li>
                <li>
                  The time order is synthetic, and RT-J's sampler prefers the latest rows. One run with that preference off
                  is listed above.
                </li>
                <li>
                  RT-J sees a sample of the training responses in its context; the baselines are fitted on all of them. That
                  is how an in-context model works, but it is not the same information.
                </li>
                <li>Dichotomous tables only; no item text, response times or person covariates in any model.</li>
              </ul>
            </div>
          </section>

          <section id="reproduce" aria-labelledby="reproduce-title" className="mt-20 scroll-mt-6">
            <h2 id="reproduce-title" className="h2-kit">
              How to reproduce
            </h2>
            <p className="mt-2 max-w-[68ch] text-lg text-ink-2">
              With the code (<a className="underline underline-offset-2" href="https://github.com/themilan1337/rt-item-responses">github.com/themilan1337/rt-item-responses</a>), with
              Python 3.12 and uv.
              {s.meta.rt_eval_hours !== null
                ? ` RT-J scored ${int(s.meta.rt_rows_scored)} rows in ${s.meta.rt_eval_hours} hours on a 12-core laptop CPU (${s.meta.rt_seconds_per_row} s per row).`
                : ''}
            </p>
            <pre className="mt-4 overflow-x-auto rounded-lg bg-muted px-5 py-4 font-mono text-[0.8125rem] leading-relaxed">{COMMANDS}</pre>
            <div className="mt-4 print:hidden">
              <CopyButton value={COMMANDS} copyLabel="Copy commands" showValue={false} className="rounded-md" />
            </div>
          </section>

          <section id="notes" aria-labelledby="notes-title" className="mt-20 scroll-mt-6">
            <h2 id="notes-title" className="h2-kit">
              Notes and sources
            </h2>
            <div className="mt-4 max-w-[70ch]">
              <NoteList notes={NOTE_ORDER} />
            </div>
            <div className="mt-8 flex flex-wrap items-center gap-3 print:hidden">
              <CopyButton value={CITATION} copyLabel="Copy citation" showValue={false} className="rounded-md" />
              <span className="text-sm text-ink-3">Plain text, ready to paste.</span>
            </div>
          </section>
        </main>
      </div>

      <footer className="mt-10 bg-band">
        <div className="mx-auto flex max-w-6xl px-4 py-8 text-sm text-ink-3 sm:px-8">
          <p>
            Every number on this page is read from <code className="font-mono text-[0.85em]">results/summary.json</code>, which
            the experiment's code writes.
          </p>
        </div>
      </footer>
    </div>
  )
}
