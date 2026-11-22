import { MotionConfig } from 'motion/react'
import { type ReactNode, StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { TooltipProvider } from '@/components/ui/tooltip'
// KaTeX's stylesheet first, so the kit's own rules in index.css can adjust it.
import 'katex/dist/katex.min.css'
import './index.css'

/** Shared by every HTML entry (index.html, widget.html): providers, then the page. */
export function mount(page: ReactNode) {
  createRoot(document.getElementById('root')!).render(
    <StrictMode>
      {/* reducedMotion="user": transforms and layout animations stop when the reader asks for less motion. */}
      <MotionConfig reducedMotion="user">
        <TooltipProvider delayDuration={200}>{page}</TooltipProvider>
      </MotionConfig>
    </StrictMode>,
  )
}
