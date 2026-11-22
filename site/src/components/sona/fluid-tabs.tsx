// Fluid Tabs from Sona UI, https://www.sonaui.com/docs/fluid-tabs (registry https://sonaui.com/r/fluid-tabs.json)
// MIT, Copyright (c) 2026 Dinil Thilakarathne, see site/licenses/sona-ui-LICENSE.txt.
// Modified: ported from Base UI Tabs to Radix (Tabs and a single-choice ToggleGroup),
// local colour tokens instead of Sona's, the active pill filled with ink (the neutral selected state, far above 3:1
// against the track; no outline, no border), and a visible focus outline. Kept from Sona: the shared active surface that travels between items (Motion layoutId),
// the hover cue, and the instant jump for keyboard selection and reduced motion.
import { LayoutGroup, motion, useReducedMotion } from 'motion/react'
import { Tabs as TabsPrimitive, ToggleGroup as ToggleGroupPrimitive } from 'radix-ui'
import { type ReactNode, useId, useRef } from 'react'
import { cn } from '@/lib/utils'

export interface FluidItem<T extends string> {
  value: T
  label: ReactNode
}

const SPRING = { type: 'spring', stiffness: 320, damping: 40, mass: 0.9 } as const

/** Sona's rule: a pointer choice glides, a keyboard choice (or reduced motion) lands at once. */
function useGlide() {
  const reduce = useReducedMotion()
  const keyboard = useRef(false)
  return {
    transition: () => (reduce || keyboard.current ? { duration: 0 } : SPRING),
    handlers: {
      onKeyDown: () => {
        keyboard.current = true
      },
      onPointerDown: () => {
        keyboard.current = false
      },
    },
  }
}

const focusRing =
  'outline-hidden focus-visible:z-10 focus-visible:outline-2 focus-visible:outline-solid focus-visible:outline-offset-2 focus-visible:outline-ring'

/**
 * Segmented control: one choice out of two to five. The selected pill travels to the new choice, so the eye
 * follows the change. Radix ToggleGroup underneath (arrow keys move, Space or Enter selects).
 */
export function FluidToggleGroup<T extends string>({
  value,
  onValueChange,
  items,
  className,
  ...aria
}: {
  value: T
  onValueChange: (value: T) => void
  items: FluidItem<T>[]
  className?: string
  'aria-label'?: string
  'aria-labelledby'?: string
}) {
  const id = useId()
  const glide = useGlide()
  return (
    <ToggleGroupPrimitive.Root
      type="single"
      value={value}
      // Radix sends '' when the active item is pressed again; a segmented control always keeps one choice.
      onValueChange={(v) => v && onValueChange(v as T)}
      // The track is the sheet's own tone with a hairline of shadow, so it reads as one control on a grey tray.
      className={cn('inline-flex w-fit gap-0.5 rounded-[10px] bg-card p-1 shadow-[0_1px_2px_rgb(0_0_0/0.08)]', className)}
      {...aria}
    >
      <LayoutGroup id={id}>
        {items.map((item) => (
          <ToggleGroupPrimitive.Item
            key={item.value}
            value={item.value}
            {...glide.handlers}
            className={cn(
              'group relative inline-flex h-8 min-w-12 items-center justify-center rounded-md px-3 font-sans text-sm font-medium text-ink-2 transition-colors duration-150 hover:text-foreground data-[state=on]:text-primary-foreground',
              focusRing,
            )}
          >
            <span
              aria-hidden
              className="pointer-events-none absolute inset-0 rounded-md bg-accent opacity-0 transition-opacity duration-150 group-hover:opacity-100 group-data-[state=on]:opacity-0"
            />
            {value === item.value && (
              <motion.span
                aria-hidden
                layoutId={`${id}-active`}
                transition={glide.transition()}
                className="pointer-events-none absolute inset-0 rounded-md bg-primary shadow-[0_1px_2px_rgb(0_0_0/0.2)]"
              />
            )}
            <span className="relative">{item.label}</span>
          </ToggleGroupPrimitive.Item>
        ))}
      </LayoutGroup>
    </ToggleGroupPrimitive.Root>
  )
}

/**
 * Tab list with Sona's underline variant: a 2 px rule travels under the active tab. Use inside the kit's
 * `Tabs` (Radix Tabs Root, controlled) and keep `TabsContent` as it is.
 */
export function FluidTabsList<T extends string>({
  value,
  items,
  className,
  'aria-label': ariaLabel,
}: {
  value: T
  items: FluidItem<T>[]
  className?: string
  'aria-label'?: string
}) {
  const id = useId()
  const glide = useGlide()
  return (
    <TabsPrimitive.List aria-label={ariaLabel} className={cn('flex w-fit gap-1', className)}>
      <LayoutGroup id={id}>
        {items.map((item) => (
          <TabsPrimitive.Trigger
            key={item.value}
            value={item.value}
            {...glide.handlers}
            className={cn(
              'group relative inline-flex h-9 items-center px-3 font-sans text-sm font-medium text-ink-2 transition-colors duration-150 hover:text-foreground data-[state=active]:text-foreground',
              focusRing,
            )}
          >
            <span
              aria-hidden
              className="pointer-events-none absolute inset-x-3 bottom-0 h-0.5 rounded-full bg-tick opacity-0 transition-opacity duration-150 group-hover:opacity-100 group-data-[state=active]:opacity-0"
            />
            {value === item.value && (
              <motion.span
                aria-hidden
                layoutId={`${id}-active`}
                transition={glide.transition()}
                className="pointer-events-none absolute inset-x-3 bottom-0 h-0.5 rounded-full bg-primary"
              />
            )}
            <span className="relative">{item.label}</span>
          </TabsPrimitive.Trigger>
        ))}
      </LayoutGroup>
    </TabsPrimitive.List>
  )
}
