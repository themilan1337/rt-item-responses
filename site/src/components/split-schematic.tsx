import type React from 'react'

/**
 * Figure 3: how responses are held out. A schematic, not data: persons as rows, items as columns.
 * Calibration rows are all training; for each evaluation row, k cells are shown (observed history),
 * the last cells are held out (hatched) and the rest are not used at this k. No hue: tone and hatch only.
 */
const COLS = 24
const CAL_ROWS = 9
const EVAL_ROWS = 4
const K = 7
const HELD = 4
const CELL = 11
const GAP = 3
const STEP = CELL + GAP
const SPLIT_GAP = 14

// A fixed shuffle per evaluation row, so the held-out cells sit at different items for different persons.
const ORDERS = [
  [5, 17, 2, 11, 20, 8, 14, 0, 22, 3, 9, 16, 6, 19, 12, 1, 23, 10, 4, 15, 21, 7, 13, 18],
  [12, 3, 19, 7, 0, 22, 15, 9, 4, 17, 1, 11, 20, 6, 14, 23, 2, 18, 8, 13, 5, 21, 10, 16],
  [21, 9, 1, 14, 6, 18, 3, 11, 23, 0, 16, 8, 13, 4, 20, 10, 2, 7, 17, 22, 12, 5, 19, 15],
  [7, 14, 22, 2, 10, 19, 5, 16, 0, 12, 8, 21, 3, 17, 11, 6, 23, 13, 1, 9, 18, 4, 15, 20],
]

function Swatch({ kind }: { kind: 'seen' | 'held' | 'unused' | 'cal' }) {
  return (
    <svg width="12" height="12" aria-hidden className="shrink-0">
      {kind === 'held' ? (
        <>
          <defs>
            <pattern id="hatch-key" width="4" height="4" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
              <rect width="4" height="4" className="fill-band" />
              <line x1="0" y1="0" x2="0" y2="4" className="stroke-ink-3" strokeWidth="1.6" />
            </pattern>
          </defs>
          <rect width="12" height="12" rx="2" fill="url(#hatch-key)" />
        </>
      ) : (
        <rect
          width="12"
          height="12"
          rx="2"
          className={kind === 'seen' ? 'fill-foreground' : kind === 'cal' ? 'fill-ink-2' : 'fill-band'}
          fillOpacity={kind === 'cal' ? 0.35 : 1}
        />
      )}
    </svg>
  )
}

export function SchematicKey({ k }: { k: React.ReactNode }) {
  const row = 'flex items-center gap-2'
  return (
    <ul className="mt-4 grid gap-x-8 gap-y-1.5 font-sans text-sm text-ink-2 sm:grid-cols-2">
      <li className={row}>
        <Swatch kind="cal" /> calibration response, always training data
      </li>
      <li className={row}>
        <Swatch kind="seen" />
        <span>observed history: the first {k} in the person's shuffled order</span>
      </li>
      <li className={row}>
        <Swatch kind="held" /> held out: never in any training data or RT-J input
      </li>
      <li className={row}>
        <Swatch kind="unused" />
        <span>not used at this {k}</span>
      </li>
    </ul>
  )
}

export function SplitSchematic({ calibration, evaluation }: { calibration: string; evaluation: string }) {
  const gridW = COLS * STEP - GAP
  const evalTop = CAL_ROWS * STEP + SPLIT_GAP
  const height = evalTop + EVAL_ROWS * STEP - GAP
  const labelX = gridW + 18
  const width = labelX + 190
  const cells = []
  for (let r = 0; r < CAL_ROWS; r++) {
    for (let c = 0; c < COLS; c++) {
      cells.push(<rect key={`c${r}-${c}`} x={c * STEP} y={r * STEP} width={CELL} height={CELL} rx={2} className="fill-ink-2" fillOpacity={0.35} />)
    }
  }
  ORDERS.forEach((order, r) => {
    const y = evalTop + r * STEP
    order.forEach((item, rank) => {
      const role = rank < K ? 'seen' : rank >= COLS - HELD ? 'held' : 'unused'
      const x = item * STEP
      if (role === 'seen') cells.push(<rect key={`e${r}-${item}`} x={x} y={y} width={CELL} height={CELL} rx={2} className="fill-foreground" />)
      else if (role === 'held')
        cells.push(<rect key={`e${r}-${item}`} x={x} y={y} width={CELL} height={CELL} rx={2} fill="url(#hatch)" />)
      else cells.push(<rect key={`e${r}-${item}`} x={x} y={y} width={CELL} height={CELL} rx={2} className="fill-band" />)
    })
  })
  const label = (y: number, text: string, sub?: string) => (
    <text x={labelX} y={y} className="fill-ink-2 font-sans" fontSize={12}>
      {text}
      {sub ? (
        <tspan x={labelX} dy={15} className="fill-ink-3">
          {sub}
        </tspan>
      ) : null}
    </text>
  )
  return (
    <svg
      viewBox={`0 0 ${width} ${height + 4}`}
      className="block h-auto w-full max-w-[620px] min-w-[520px]"
      role="img"
      aria-label="Schematic grid of persons by items. The top rows, calibration persons, are all used for training. In each bottom row, an evaluation person, a few cells are observed history, four are held out and hatched, and the rest are not used at this k."
    >
      <defs>
        <pattern id="hatch" width="4" height="4" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
          <rect width="4" height="4" className="fill-band" />
          <line x1="0" y1="0" x2="0" y2="4" className="stroke-ink-3" strokeWidth="1.6" />
        </pattern>
      </defs>
      {cells}
      {label(CAL_ROWS * STEP * 0.5 - 4, `Calibration persons (${calibration})`, 'every response is training data')}
      {label(evalTop + 10, `Evaluation persons (${evaluation})`)}
    </svg>
  )
}
