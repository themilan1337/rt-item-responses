import { Info, TriangleAlert } from 'lucide-react'
import type { ReactNode } from 'react'
import { cn } from '@/lib/utils'

/** A boxed aside set apart by tone, never by a border. "note" explains; "caution" warns. The icon and the title carry the meaning, not the colour alone. */
export function Callout({
  tone = 'note',
  title,
  children,
}: {
  tone?: 'note' | 'caution'
  title: string
  children: ReactNode
}) {
  const Icon = tone === 'caution' ? TriangleAlert : Info
  return (
    <aside
      className={cn(
        'avoid-break hyphens-manual grid grid-cols-[1.25rem_minmax(0,1fr)] gap-x-3 rounded-lg px-5 py-4 font-sans text-[0.9375rem] leading-relaxed',
        tone === 'caution' ? 'bg-caution-wash' : 'bg-note',
      )}
    >
      <Icon className={cn('mt-0.5 size-5', tone === 'caution' ? 'text-caution-ink' : 'text-ink-2')} aria-hidden />
      <div>
        <p className="font-semibold text-foreground">{title}</p>
        <div className="mt-1 text-ink-2">{children}</div>
      </div>
    </aside>
  )
}
