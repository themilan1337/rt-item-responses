import { ThemeToggle } from '@/components/kit/theme-toggle'
import { cn } from '@/lib/utils'

export interface PageLink {
  href: string
  label: string
  /** Lane change: a shorter label below 640 px, so the strip stays one line on a phone. */
  short?: string
  current?: boolean
}

/**
 * The strip above the title block: what this page belongs to (one label, or links between a few related pages)
 * and the theme toggle. Hidden in print.
 */
export function PageHeader({ links }: { links: PageLink[] }) {
  return (
    <div className="mx-auto flex max-w-6xl items-center justify-between gap-4 px-4 py-4 sm:px-8 print:hidden">
      <nav aria-label="Pages" className="-ml-2 flex items-center gap-1 font-sans text-sm">
        {links.map((l) => (
          <a
            key={l.href}
            href={l.href}
            aria-current={l.current ? 'page' : undefined}
            className={cn(
              'rounded-md px-2 py-1.5 no-underline underline-offset-[6px] transition-colors',
              l.current
                ? 'font-medium text-foreground underline decoration-primary decoration-2'
                : 'text-ink-2 hover:bg-accent hover:text-foreground',
            )}
          >
            {l.short ? (
              <>
                <span className="sm:hidden">{l.short}</span>
                <span className="hidden sm:inline">{l.label}</span>
              </>
            ) : (
              l.label
            )}
          </a>
        ))}
      </nav>
      <ThemeToggle />
    </div>
  )
}

