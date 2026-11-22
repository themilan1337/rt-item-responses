import type { ReactNode } from 'react'
import { Popover, PopoverContent, PopoverTrigger } from '@/components/ui/popover'

export interface Note {
  id: string
  text: ReactNode
}

/**
 * A numbered reference mark. Click or press Enter to read the note in place;
 * the full list stays at the end of the page (and in print).
 */
export function FootnoteRef({ n, note }: { n: number; note: Note }) {
  return (
    <Popover>
      <PopoverTrigger asChild>
        <button
          type="button"
          id={`ref-${note.id}`}
          aria-label={`Note ${n}`}
          className="nums ml-px inline-flex -translate-y-[0.4em] items-center rounded-xs px-0.5 font-sans text-[0.68em] font-semibold text-ink-2 hover:bg-accent hover:text-foreground"
        >
          [{n}]
        </button>
      </PopoverTrigger>
      <PopoverContent className="w-80 font-sans text-sm leading-relaxed text-ink-2" side="top">
        <span className="nums mr-1 text-ink-3">{n}.</span>
        {note.text}
      </PopoverContent>
    </Popover>
  )
}

export function NoteList({ notes }: { notes: Note[] }) {
  return (
    <ol className="nums space-y-2 font-sans text-sm text-ink-2">
      {notes.map((note, i) => (
        <li key={note.id} id={`note-${note.id}`} className="grid grid-cols-[1.75rem_minmax(0,1fr)]">
          <span className="text-ink-3">{i + 1}.</span>
          <span>
            {note.text}{' '}
            <a href={`#ref-${note.id}`} aria-label={`Back to reference ${i + 1}`} className="print-hide no-underline">
              ↩
            </a>
          </span>
        </li>
      ))}
    </ol>
  )
}
