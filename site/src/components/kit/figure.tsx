import type { ReactNode } from 'react'

/**
 * A numbered figure with a caption under it. The caption says what to see, then where it came from.
 * `framed` sets the figure on a floating sheet (no border); `false` when it already sits in a panel.
 */
export function Figure({
  n,
  caption,
  source,
  framed = true,
  children,
}: {
  n: number
  caption: ReactNode
  source?: ReactNode
  framed?: boolean
  children: ReactNode
}) {
  return (
    <figure className="avoid-break">
      {framed ? <div className="shadow-sheet overflow-hidden rounded-xl bg-card p-4 sm:p-6">{children}</div> : children}
      <figcaption className="mt-3 max-w-[70ch] font-sans text-sm text-ink-2">
        <span className="font-semibold text-foreground">Figure {n}.</span> {caption}
        {source ? <span className="mt-1 block text-ink-3">{source}</span> : null}
      </figcaption>
    </figure>
  )
}
