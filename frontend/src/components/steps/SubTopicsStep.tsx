import { useState } from 'react'
import {
  DndContext,
  KeyboardSensor,
  PointerSensor,
  closestCenter,
  useSensor,
  useSensors,
  type DragEndEvent,
} from '@dnd-kit/core'
import {
  SortableContext,
  arrayMove,
  sortableKeyboardCoordinates,
  useSortable,
  verticalListSortingStrategy,
} from '@dnd-kit/sortable'
import { CSS } from '@dnd-kit/utilities'
import type { SubTopic } from '../../lib/api'
import { GripIcon, PlusIcon, XIcon } from '../icons'
import { Button, Section } from '../ui'

type Item = { key: string; title: string; description: string }

type Props = {
  subTopics: SubTopic[]
  onAnswer: (answer: unknown) => Promise<void>
}

let nextKey = 0
const newKey = () => `s${nextKey++}`

/** The proposed plan as cards: drag to reorder, click any text to edit, add or remove sections. */
export function SubTopicsStep({ subTopics, onAnswer }: Props) {
  const [items, setItems] = useState<Item[]>(() =>
    subTopics.map((t) => ({ key: newKey(), title: t.title, description: t.description })),
  )
  const [edited, setEdited] = useState(false)
  const [busy, setBusy] = useState(false)

  const sensors = useSensors(
    useSensor(PointerSensor, { activationConstraint: { distance: 4 } }), // a click still edits text
    useSensor(KeyboardSensor, { coordinateGetter: sortableKeyboardCoordinates }),
  )

  function update(next: Item[]) {
    setEdited(true)
    setItems(next)
  }

  function onDragEnd({ active, over }: DragEndEvent) {
    if (!over || active.id === over.id) return
    const from = items.findIndex((i) => i.key === active.id)
    const to = items.findIndex((i) => i.key === over.id)
    update(arrayMove(items, from, to))
  }

  async function approve() {
    setBusy(true)
    const answer = edited
      ? {
          approved: true,
          sub_topics: items
            .filter((t) => t.title.trim())
            .map((t) => ({ title: t.title.trim(), description: t.description.trim(), keywords: [] })),
        }
      : { approved: true }
    await onAnswer(answer).finally(() => setBusy(false))
  }

  return (
    <Section title="Proposed plan" aside={<span className="text-sm text-faint">{items.length} sections</span>}>
      <p className="text-sm text-muted">
        Each section is researched separately. Drag the handle to reorder, or click any text to change it.
      </p>

      <DndContext sensors={sensors} collisionDetection={closestCenter} onDragEnd={onDragEnd}>
        <SortableContext items={items.map((i) => i.key)} strategy={verticalListSortingStrategy}>
          <ol className="space-y-3">
            {items.map((item, index) => (
              <SectionCard
                key={item.key}
                item={item}
                index={index}
                onChange={(field, value) =>
                  update(items.map((i) => (i.key === item.key ? { ...i, [field]: value } : i)))
                }
                onRemove={() => update(items.filter((i) => i.key !== item.key))}
              />
            ))}
          </ol>
        </SortableContext>
      </DndContext>

      {items.length < 10 && (
        <button
          type="button"
          onClick={() => update([...items, { key: newKey(), title: '', description: '' }])}
          className="flex w-full items-center justify-center gap-2 rounded-lg border border-dashed border-line-strong py-3 text-sm text-muted hover:border-accent hover:text-accent"
        >
          <PlusIcon /> Add a section
        </button>
      )}

      <div className="flex items-center gap-4 pt-2">
        <Button onClick={approve} disabled={busy || !items.some((t) => t.title.trim())}>
          {busy ? 'Sending…' : edited ? 'Approve edited plan' : 'Approve plan'}
        </Button>
        <span className="text-sm text-faint">
          {edited ? 'Your changes will be used for research.' : 'Research starts after you approve.'}
        </span>
      </div>
    </Section>
  )
}

function SectionCard(props: {
  item: Item
  index: number
  onChange: (field: 'title' | 'description', value: string) => void
  onRemove: () => void
}) {
  const { item, index, onChange, onRemove } = props
  const { attributes, listeners, setNodeRef, setActivatorNodeRef, transform, transition, isDragging } = useSortable({
    id: item.key,
  })

  const bare =
    'field-sizing-content w-full resize-none border-0 bg-transparent p-0 placeholder:text-faint focus:outline-none focus:ring-0'

  return (
    <li
      ref={setNodeRef}
      style={{ transform: CSS.Transform.toString(transform), transition }}
      className={`group flex items-start gap-3 rounded-lg border bg-surface px-4 py-4 ${
        isDragging ? 'relative z-10 border-accent shadow-xl' : 'border-line hover:border-line-strong'
      }`}
    >
      <button
        type="button"
        ref={setActivatorNodeRef}
        {...attributes}
        {...listeners}
        aria-label={`Drag section ${index + 1}`}
        className="mt-1 cursor-grab touch-none rounded p-1 text-faint hover:bg-line/60 hover:text-ink active:cursor-grabbing"
      >
        <GripIcon />
      </button>
      <span className="mt-0.5 w-6 shrink-0 font-serif text-xl text-faint">{index + 1}</span>
      <div className="min-w-0 flex-1 space-y-1">
        <input
          value={item.title}
          onChange={(e) => onChange('title', e.target.value)}
          placeholder="Section title"
          aria-label={`Section ${index + 1} title`}
          className={`${bare} font-serif text-xl font-semibold`}
        />
        <textarea
          rows={1}
          value={item.description}
          onChange={(e) => onChange('description', e.target.value)}
          placeholder="What this section should cover"
          aria-label={`Section ${index + 1} description`}
          className={`${bare} text-sm leading-relaxed text-muted`}
        />
      </div>
      <button
        type="button"
        onClick={onRemove}
        aria-label={`Remove section ${index + 1}`}
        className="rounded p-1.5 text-faint opacity-0 hover:bg-rose-50 hover:text-mark-remove focus:opacity-100 group-hover:opacity-100"
      >
        <XIcon />
      </button>
    </li>
  )
}