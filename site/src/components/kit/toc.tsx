import { useEffect, useMemo, useState } from 'react'
import { cn } from '@/lib/utils'

export interface TocItem {
  id: string
  title: string
}

function useActiveSection(ids: string[]) {
  const [active, setActive] = useState(ids[0])
  useEffect(() => {
    const observer = new IntersectionObserver(
      (entries) => {
        const visible = entries.filter((e) => e.isIntersecting).sort((a, b) => a.boundingClientRect.top - b.boundingClientRect.top)
        if (visible[0]) setActive(visible[0].target.id)
      },
      { rootMargin: '-10% 0% -65% 0%' },
    )
    ids.forEach((id) => {
      const el = document.getElementById(id)
      if (el) observer.observe(el)
    })
    return () => observer.disconnect()
  }, [ids])
  return active
}

/** Sticky contents rail for wide screens; a native disclosure on phones. Plain links, so it works without JS. */
export function Toc({ items }: { items: TocItem[] }) {
  const ids = useMemo(() => items.map((i) => i.id), [items])
  const active = useActiveSection(ids)
  const list = (
    <ol className="space-y-1 text-sm">
      {items.map((item) => (
        <li key={item.id}>
          <a
            href={`#${item.id}`}
            aria-current={active === item.id ? 'location' : undefined}
            className={cn(
              // The current section is set in ink and medium weight on a band of tone: no rule, no colour.
              'block rounded-md px-3 py-1 no-underline transition-colors',
              active === item.id ? 'bg-muted font-medium text-foreground' : 'text-ink-3 hover:bg-accent hover:text-foreground',
            )}
          >
            {item.title}
          </a>
        </li>
      ))}
    </ol>
  )
  return (
    <>
      <nav aria-label="Contents" className="print-hide sticky top-8 hidden self-start xl:block">
        <p className="mb-2 pl-3 text-sm font-semibold text-foreground">Contents</p>
        {list}
      </nav>
      <details className="print-hide rounded-lg bg-muted px-4 py-3 xl:hidden">
        <summary className="cursor-pointer text-sm font-medium">Contents</summary>
        <nav aria-label="Contents" className="mt-3">
          {list}
        </nav>
      </details>
    </>
  )
}
