import { useState, type KeyboardEvent } from 'react'
import { PlusIcon, XIcon } from './icons'

type Props = { value: string[]; onChange: (next: string[]) => void; max?: number; placeholder?: string }

/** Keywords as removable chips; type one and press Enter or the plus button to add it. */
export function KeywordInput({ value, onChange, max = 10, placeholder = 'Add a keyword' }: Props) {
  const [text, setText] = useState('')
  const full = value.length >= max

  function add() {
    const word = text.trim()
    if (!word || full) return
    if (!value.some((v) => v.toLowerCase() === word.toLowerCase())) onChange([...value, word])
    setText('')
  }

  function onKey(e: KeyboardEvent<HTMLInputElement>) {
    if (e.key === 'Enter') {
      e.preventDefault()
      add()
    }
    if (e.key === 'Backspace' && !text && value.length) onChange(value.slice(0, -1))
  }

  return (
    <div className="space-y-3">
      {value.length > 0 && (
        <ul className="flex flex-wrap gap-2">
          {value.map((word) => (
            <li
              key={word}
              className="inline-flex items-center gap-1.5 rounded-full border border-line-strong bg-surface py-1 pl-3 pr-1.5 text-sm"
            >
              {word}
              <button
                type="button"
                onClick={() => onChange(value.filter((v) => v !== word))}
                aria-label={`Remove ${word}`}
                className="rounded-full p-1 text-faint hover:bg-line hover:text-ink"
              >
                <XIcon className="h-3 w-3" />
              </button>
            </li>
          ))}
        </ul>
      )}
      <div className="flex gap-2">
        <input
          value={text}
          disabled={full}
          onChange={(e) => setText(e.target.value)}
          onKeyDown={onKey}
          placeholder={full ? `Up to ${max} keywords` : placeholder}
          maxLength={60}
          className="h-10 w-full rounded-md border border-line-strong bg-white px-3 text-sm placeholder:text-faint focus:border-accent focus:outline-none focus:ring-2 focus:ring-accent/15 disabled:bg-paper"
        />
        <button
          type="button"
          onClick={add}
          disabled={!text.trim() || full}
          aria-label="Add keyword"
          className="flex h-10 w-10 shrink-0 items-center justify-center rounded-md border border-line-strong bg-surface text-muted hover:bg-paper hover:text-ink disabled:opacity-40"
        >
          <PlusIcon />
        </button>
      </div>
    </div>
  )
}