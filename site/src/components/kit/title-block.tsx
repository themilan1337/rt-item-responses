import type { ReactNode } from 'react'

export interface TitleRow {
  label: string
  value: ReactNode
}

/**
 * The title block of a research note: a sheet floating on the paper, with a label column set in a faint band of
 * tone (the notebook margin, drawn without a line). The page's one signature element; use it once, at the top.
 */
export function TitleBlock({
  kind,
  title,
  lede,
  rows,
}: {
  kind: string
  title: ReactNode
  lede: ReactNode
  rows: TitleRow[]
}) {
  return (
    <header className="shadow-sheet relative overflow-hidden rounded-xl bg-card">
      {/* The margin: a band of tone behind the label column, from top to bottom of the sheet. */}
      <div aria-hidden className="pointer-events-none absolute inset-y-0 left-0 hidden w-40 bg-band sm:block" />
      <div className="relative grid grid-cols-[minmax(0,1fr)] sm:grid-cols-[10rem_minmax(0,1fr)]">
        <p className="nums px-6 pt-7 text-sm font-medium text-ink-3 sm:px-6 sm:pt-11 sm:text-right">{kind}</p>
        <div className="px-6 pb-8 pt-2 sm:px-10 sm:pb-10 sm:pt-10">
          <h1 className="font-heading text-3xl font-bold tracking-[-0.025em] text-balance sm:text-4xl lg:text-5xl xl:text-6xl xl:tracking-[-0.03em]">
            {title}
          </h1>
          <p className="mt-5 max-w-[54ch] text-xl text-ink-2 text-pretty">{lede}</p>
        </div>
      </div>
      <dl className="relative bg-band pt-3 pb-5 text-sm sm:bg-transparent sm:pt-0 sm:pb-8">
        {rows.map((r) => (
          <div key={r.label} className="grid grid-cols-[minmax(0,1fr)] sm:grid-cols-[10rem_minmax(0,1fr)]">
            <dt className="px-6 pt-2 text-ink-3 sm:py-1.5 sm:text-right">{r.label}</dt>
            <dd className="px-6 pb-1 text-foreground sm:px-10 sm:py-1.5">{r.value}</dd>
          </div>
        ))}
      </dl>
    </header>
  )
}
