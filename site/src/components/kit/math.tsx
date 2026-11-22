import type { Typeset } from '@/lib/tex'
import { cn } from '@/lib/utils'

/**
 * A typeset formula: <Formula expr={tex`\hat p`} /> inline, or <Formula expr={texBlock`...`} /> on its own line
 * (centred, as in a paper, and scrolling sideways on a narrow phone instead of overflowing). Inline formulas never
 * break across lines. Screen readers read the MathML that KaTeX puts beside the visual HTML; `label` adds plain
 * words when the formula needs them.
 */
export function Formula({ expr, label, className }: { expr: Typeset; label?: string; className?: string }) {
  if (expr.display) {
    return (
      <div
        className={cn('kit-math-display', className)}
        role={label ? 'math' : undefined}
        aria-label={label}
        dangerouslySetInnerHTML={{ __html: expr.html }}
      />
    )
  }
  return <span className={cn('kit-math', className)} aria-label={label} dangerouslySetInnerHTML={{ __html: expr.html }} />
}
