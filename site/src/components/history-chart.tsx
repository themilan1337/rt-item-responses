import { useState } from 'react'
import { Area, CartesianGrid, ComposedChart, Line, ReferenceLine, XAxis, YAxis } from 'recharts'
import { Formula } from '@/components/kit/math'
import { type ChartConfig, ChartContainer, ChartTooltip } from '@/components/ui/chart'
import { domainFor, symmetricDomain } from '@/lib/axis'
import { tex } from '@/lib/tex'
import { fmt, fmtDiff, fmtInterval, int, xPos } from '@/lib/format'
import {
  curve,
  diffs,
  METHOD_LABEL,
  METHOD_ORDER,
  METRIC_AXIS,
  type MethodId,
  type MetricId,
  summary,
  type TableInfo,
} from '@/lib/results'

/** Plot inset (YAxis width + margins) shared by Figures 1 and 2, so each k lines up across the two rows. */
const MARGIN = { top: 14, right: 14, bottom: 4, left: 4 }
const Y_WIDTH = 46

// Colour follows the method, never its rank. Three methods carry hue; the other four are grey context.
const config = {
  rt: { label: 'RT-J', color: 'var(--series-2)' },
  '2pl': { label: '2PL', color: 'var(--series-1)' },
  item: { label: 'Item mean', color: 'var(--series-3)' },
} satisfies ChartConfig
const STYLE: Record<MethodId, { stroke: string; width: number; dash?: string }> = {
  rt: { stroke: 'var(--series-2)', width: 2 },
  '2pl': { stroke: 'var(--series-1)', width: 2 },
  item: { stroke: 'var(--series-3)', width: 2, dash: '6 3' },
  '1pl': { stroke: 'var(--tick)', width: 1.25 },
  item_person: { stroke: 'var(--tick)', width: 1.25 },
  person: { stroke: 'var(--tick)', width: 1.25 },
  global: { stroke: 'var(--ink-3)', width: 1, dash: '2 3' },
}
const DRAW_ORDER: MethodId[] = ['global', 'person', 'item_person', '1pl', 'item', '2pl', 'rt']

type Row = { x: number; k: number } & Record<string, number | [number, number] | null>

function rowsFor(t: TableInfo, metric: MetricId): Row[] {
  const byMethod = Object.fromEntries(METHOD_ORDER.map((m) => [m, curve(t.id, m, metric)]))
  return t.rungs.map((k) => {
    const row: Row = { x: xPos(k), k }
    for (const m of METHOD_ORDER) {
      const c = byMethod[m].find((p) => p.k === k)
      row[m] = c?.ran ? c.value : null
      row[`${m}_band`] = c?.ran && c.lo !== null && c.hi !== null ? [c.lo, c.hi] : null
    }
    return row
  })
}

function xTicks(t: TableInfo) {
  return [...[0, 1, 4, 16, 64].filter((k) => 2 * k <= t.pool), t.pool]
}

export function Legend() {
  const key = (m: MethodId) => (
    <svg width="22" height="10" aria-hidden className="shrink-0">
      <line x1="1" x2="21" y1="5" y2="5" stroke={STYLE[m].stroke} strokeWidth={STYLE[m].width} strokeDasharray={STYLE[m].dash} strokeLinecap="round" />
      {m === 'rt' ? <circle cx="11" cy="5" r="3.5" fill={STYLE.rt.stroke} stroke="var(--card)" strokeWidth="1.5" /> : null}
    </svg>
  )
  const items: [MethodId, string][] = [
    ['rt', `RT-J (context ${int(summary.meta.context)})`],
    ['2pl', '2PL'],
    ['item', 'Item mean'],
    ['1pl', 'Other baselines'],
    ['global', 'No skill (global rate)'],
  ]
  return (
    <ul className="flex flex-wrap gap-x-5 gap-y-1.5 font-sans text-sm text-ink-2" aria-label="Legend">
      {items.map(([m, label]) => (
        <li key={m} className="flex items-center gap-2">
          {key(m)}
          {label}
        </li>
      ))}
    </ul>
  )
}

function TooltipBody({ t, metric, k }: { t: TableInfo; metric: MetricId; k: number }) {
  return (
    <div className="shadow-float min-w-[18rem] rounded-md bg-popover px-3 py-2.5 font-sans text-xs text-popover-foreground">
      <p className="mb-1.5 font-medium text-foreground">
        {t.name}, <Formula expr={tex`k`} /> = {k}
        {k === t.pool ? ' (full history)' : ''}
      </p>
      <ul className="space-y-1">
        {METHOD_ORDER.map((m) => {
          const c = curve(t.id, m, metric).find((p) => p.k === k)
          return (
            <li key={m} className="grid grid-cols-[0.875rem_minmax(max-content,1fr)_auto] items-center gap-x-3">
              <svg width="14" height="6" aria-hidden>
                <line x1="1" x2="13" y1="3" y2="3" stroke={STYLE[m].stroke} strokeWidth={Math.max(1.5, STYLE[m].width)} strokeDasharray={STYLE[m].dash} />
              </svg>
              <span className="whitespace-nowrap text-ink-2">{METHOD_LABEL[m]}</span>
              <span className="nums text-right whitespace-nowrap text-foreground">
                {c?.ran && c.value !== null ? (
                  <>
                    {fmt(c.value, metric)}
                    {m === 'global' && metric === 'auc' ? null : (
                      <span className="ml-1.5 text-ink-3">{fmtInterval(c.lo!, c.hi!, metric)}</span>
                    )}
                  </>
                ) : (
                  <span className="text-ink-3">not run at <Formula expr={tex`k`} /> = {k}</span>
                )}
              </span>
            </li>
          )
        })}
      </ul>
      <p className="mt-1.5 text-ink-3">n = {summary.meta.rows_per_table} held-out responses</p>
    </div>
  )
}

const axisClass =
  'aspect-auto w-full font-sans [&_.recharts-cartesian-axis-tick_text]:fill-ink-3 [&_.recharts-cartesian-grid_line]:stroke-chart-grid'

// Hover is synced across a figure's three panels (the guide line moves in all of them); the tooltip shows only on
// the panel under the pointer or keyboard focus, so it never covers the other two.
type Active = { active: string | null; setActive: (id: string | null) => void }

function HistoryPanel({ t, metric, showY, active, setActive }: { t: TableInfo; metric: MetricId; showY: boolean } & Active) {
  const data = rowsFor(t, metric)
  const values = data.flatMap((r) =>
    METHOD_ORDER.flatMap((m) => {
      const band = r[`${m}_band`] as [number, number] | null
      const v = r[m] as number | null
      return [...(band ?? []), ...(v === null ? [] : [v])]
    }),
  )
  const { domain, ticks } = domainFor(values)
  const yFmt = (v: number) => (metric === 'accuracy' ? `${Math.round(v * 100)}%` : v.toFixed(metric === 'logloss' ? 2 : 2))
  const rt0 = data[0].rt as number | null
  const isActive = active === t.id
  return (
    <div
      className={`relative min-w-0 ${isActive ? 'z-10' : ''}`}
      onPointerEnter={() => setActive(t.id)}
      onFocus={() => setActive(t.id)}
    >
      <p className="font-sans text-sm font-semibold text-foreground">{t.name}</p>
      <p className="nums mb-1 font-sans text-xs text-ink-3">
        {int(t.persons)} persons, {t.items} items
      </p>
      <ChartContainer
        config={config}
        role="img"
        tabIndex={0}
        aria-label={`${t.name}: ${METRIC_AXIS[metric]} of seven methods against observed responses per person, k from 0 to ${t.pool}. The Table tab lists every value.`}
        className={`${axisClass} h-[200px] sm:h-[220px]`}
      >
        <ComposedChart data={data} margin={MARGIN} syncId="history" syncMethod="value">
          <CartesianGrid vertical={false} />
          <XAxis
            dataKey="x"
            type="number"
            domain={[-0.25, xPos(t.pool) + 0.25]}
            ticks={xTicks(t).map(xPos)}
            tickFormatter={(v: number) => String(Math.round(2 ** v - 1))}
            tickLine={false}
            axisLine={{ stroke: 'var(--chart-axis)' }}
            fontSize={12}
            className="nums"
          />
          <YAxis
            domain={domain}
            ticks={ticks}
            tickFormatter={yFmt}
            tickLine={false}
            axisLine={false}
            width={Y_WIDTH}
            fontSize={12}
            className="nums"
            label={
              showY
                ? { value: METRIC_AXIS[metric], angle: -90, position: 'insideLeft', offset: 2, fill: 'var(--ink-3)', fontSize: 12, style: { textAnchor: 'middle' } }
                : undefined
            }
          />
          <ReferenceLine x={0} stroke="var(--chart-axis)" strokeDasharray="1 3" ifOverflow="extendDomain" />
          <Area dataKey="2pl_band" stroke="none" fill="var(--series-1)" fillOpacity={0.08} isAnimationActive={false} activeDot={false} connectNulls={false} />
          <Area dataKey="rt_band" stroke="none" fill="var(--series-2)" fillOpacity={0.12} isAnimationActive={false} activeDot={false} connectNulls={false} />
          {DRAW_ORDER.map((m) => (
            <Line
              key={m}
              dataKey={m}
              type="linear"
              stroke={STYLE[m].stroke}
              strokeWidth={STYLE[m].width}
              strokeDasharray={STYLE[m].dash}
              dot={m === 'rt' ? { r: 4, fill: STYLE.rt.stroke, stroke: 'var(--card)', strokeWidth: 2 } : false}
              activeDot={m === 'rt' || m === '2pl' ? { r: 4, stroke: 'var(--card)', strokeWidth: 2 } : false}
              isAnimationActive={false}
              connectNulls={false}
            />
          ))}
          {rt0 !== null ? (
            <ReferenceLine
              segment={[
                { x: 0, y: rt0 },
                { x: 0, y: rt0 },
              ]}
              stroke="none"
              // A halo in the sheet colour keeps the value legible where baseline lines cross it.
              label={{
                value: fmt(rt0, metric),
                position: 'right',
                offset: 8,
                fill: 'var(--muted-foreground)',
                fontSize: 12,
                style: { paintOrder: 'stroke', stroke: 'var(--card)', strokeWidth: 4, strokeLinejoin: 'round' },
              }}
            />
          ) : null}
          <ChartTooltip
            cursor={{ stroke: 'var(--chart-axis)', strokeWidth: 1 }}
            content={({ active, payload }) =>
              active && payload?.length && isActive ? <TooltipBody t={t} metric={metric} k={Number(payload[0].payload.k)} /> : null
            }
          />
        </ComposedChart>
      </ChartContainer>
    </div>
  )
}

export function HistoryPanels({ metric }: { metric: MetricId }) {
  const [active, setActive] = useState<string | null>(null)
  return (
    <div>
      <div className="grid gap-x-6 gap-y-6 md:grid-cols-3">
        {summary.tables.map((t, i) => (
          <HistoryPanel key={t.id} t={t} metric={metric} showY={i === 0} active={active} setActive={setActive} />
        ))}
      </div>
      <p className="mt-2 text-center font-sans text-xs text-ink-3">
        Observed responses per person, <Formula expr={tex`k`} /> (log scale, plotted at <Formula expr={tex`k + 1`} />)
      </p>
    </div>
  )
}

function DiffPanel({
  t,
  metric,
  showY,
  dom,
  active,
  setActive,
}: { t: TableInfo; metric: MetricId; showY: boolean; dom: ReturnType<typeof symmetricDomain> } & Active) {
  const data = t.rungs.map((k) => {
    const d = diffs(t.id, metric).find((p) => p.k === k)
    return { x: xPos(k), k, v: d ? d.value : null, band: d ? [d.lo, d.hi] : null }
  })
  const yFmt = (v: number) => (metric === 'accuracy' ? `${Math.round(v * 100)}` : v.toFixed(2))
  const who = metric === 'logloss' ? '2PL minus RT-J' : 'RT-J minus 2PL'
  const activePanel = active
  return (
    <div
      className={`relative min-w-0 ${activePanel === t.id ? 'z-10' : ''}`}
      onPointerEnter={() => setActive(t.id)}
      onFocus={() => setActive(t.id)}
    >
      <p className="mb-1 font-sans text-sm font-semibold text-foreground md:sr-only">{t.name}</p>
      <ChartContainer
        config={config}
        role="img"
        tabIndex={0}
        aria-label={`${t.name}: ${who} in ${METRIC_AXIS[metric]}, with paired 95% intervals, against k. Above zero, RT-J is better. The Table tab lists every value.`}
        className={`${axisClass} h-[120px] sm:h-[130px]`}
      >
        <ComposedChart data={data} margin={MARGIN} syncId="history" syncMethod="value">
          <CartesianGrid vertical={false} />
          <XAxis
            dataKey="x"
            type="number"
            domain={[-0.25, xPos(t.pool) + 0.25]}
            ticks={xTicks(t).map(xPos)}
            tickFormatter={(v: number) => String(Math.round(2 ** v - 1))}
            tickLine={false}
            axisLine={false}
            fontSize={12}
            className="nums"
          />
          <YAxis domain={dom.domain} ticks={dom.ticks} tickFormatter={yFmt} tickLine={false} axisLine={false} width={Y_WIDTH} fontSize={12} className="nums" />
          <ReferenceLine y={0} stroke="var(--ink-3)" strokeWidth={1} />
          {showY ? (
            <>
              <ReferenceLine y={dom.domain[1]} stroke="none" label={{ value: 'RT-J better', position: 'insideTopLeft', fill: 'var(--ink-3)', fontSize: 11, offset: 4 }} />
              <ReferenceLine y={dom.domain[0]} stroke="none" label={{ value: '2PL better', position: 'insideBottomLeft', fill: 'var(--ink-3)', fontSize: 11, offset: 4 }} />
            </>
          ) : null}
          <Area dataKey="band" stroke="none" fill="var(--series-2)" fillOpacity={0.12} isAnimationActive={false} activeDot={false} connectNulls={false} />
          <Line dataKey="v" type="linear" stroke="var(--series-2)" strokeWidth={2} dot={{ r: 3.5, fill: 'var(--series-2)', stroke: 'var(--card)', strokeWidth: 2 }} activeDot={{ r: 4, stroke: 'var(--card)', strokeWidth: 2 }} isAnimationActive={false} connectNulls={false} />
          <ChartTooltip
            cursor={{ stroke: 'var(--chart-axis)', strokeWidth: 1 }}
            content={({ active, payload }) => {
              if (!active || !payload?.length || activePanel !== t.id) return null
              const k = Number(payload[0].payload.k)
              const d = diffs(t.id, metric).find((p) => p.k === k)
              return (
                <div className="shadow-float rounded-md bg-popover px-3 py-2 font-sans text-xs">
                  <p className="font-medium text-foreground">
                    {t.name}, <Formula expr={tex`k`} /> = {k}
                  </p>
                  <p className="nums mt-1 text-ink-2">
                    {who}:{' '}
                    {d ? (
                      <>
                        <span className="text-foreground">{fmtDiff(d.value, metric)}</span>{' '}
                        <span className="text-ink-3">{fmtInterval(d.lo, d.hi, metric, true)}</span>
                      </>
                    ) : (
                      'RT-J not run'
                    )}
                  </p>
                </div>
              )
            }}
          />
        </ComposedChart>
      </ChartContainer>
    </div>
  )
}

export function DiffPanels({ metric }: { metric: MetricId }) {
  const [active, setActive] = useState<string | null>(null)
  const all = summary.diffs.filter((d) => d.metric === metric).flatMap((d) => [d.lo, d.hi])
  const dom = symmetricDomain(all.length ? all : [0.05])
  const who = metric === 'logloss' ? '2PL minus RT-J' : 'RT-J minus 2PL'
  return (
    <div>
      <p className="mb-2 font-sans text-xs text-ink-3">
        {who} ({metric === 'accuracy' ? 'percentage points' : METRIC_AXIS[metric].split(' (')[0]}); one scale for all three tables
      </p>
      <div className="grid gap-x-6 gap-y-4 md:grid-cols-3">
        {summary.tables.map((t, i) => (
          <DiffPanel key={t.id} t={t} metric={metric} showY={i === 0} dom={dom} active={active} setActive={setActive} />
        ))}
      </div>
    </div>
  )
}
