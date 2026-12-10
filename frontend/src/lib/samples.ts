// The sample blogs shown on the welcome page. Every .md file in src/samples/ becomes one,
// picked up at build time: add or replace files, rebuild, and they appear.

export type Sample = {
  id: string
  tag: string | null
  title: string
  preview: string
  markdown: string
  minutes: number
  sections: number
}

const files = import.meta.glob('../samples/*.md', { query: '?raw', import: 'default', eager: true }) as Record<
  string,
  string
>

/** Markdown inline syntax removed, for the plain-text preview. */
const plain = (text: string) =>
  text
    .replace(/!\[[^\]]*\]\([^)]*\)/g, '')
    .replace(/\[([^\]]*)\]\([^)]*\)/g, '$1')
    .replace(/\s*\[\d+(?:,\s*\d+)*\]/g, '')
    .replace(/[*_`>#]/g, '')
    .replace(/\s+/g, ' ')
    .replace(/\s+([.,;:!?])/g, '$1')
    .trim()

function parse(path: string, raw: string): Sample | null {
  let text = raw.replace(/\r\n/g, '\n')
  let tag: string | null = null
  const front = /^---\n([\s\S]*?)\n---\n/.exec(text)
  if (front) {
    tag = /^tag:\s*(.+)$/m.exec(front[1])?.[1].trim() ?? null
    text = text.slice(front[0].length)
  }
  const title = /^#\s+(.+)$/m.exec(text)?.[1].trim()
  if (!title) return null // not a blog: no title heading

  const body = text.replace(/^#\s+.+$/m, '')
  const firstParagraph =
    body
      .split(/\n\s*\n/)
      .map((block) => block.trim())
      .find((block) => block && !/^(#|!\[|<|---|\||- |\* |\d+\. )/.test(block)) ?? ''
  const words = plain(body).split(' ').filter(Boolean).length

  return {
    id: path,
    tag,
    title: plain(title),
    preview: plain(firstParagraph),
    markdown: text,
    minutes: Math.max(1, Math.round(words / 220)),
    sections: (body.match(/^##\s+/gm) ?? []).length,
  }
}

export const SAMPLES: Sample[] = Object.entries(files)
  .filter(([path]) => !/\/readme\.md$/i.test(path))
  .sort(([a], [b]) => a.localeCompare(b))
  .map(([path, raw]) => parse(path, raw))
  .filter((s): s is Sample => s !== null)