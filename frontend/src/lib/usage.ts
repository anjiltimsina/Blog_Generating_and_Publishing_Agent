// Formatting token counts and costs the same way everywhere.

/** 184320 -> "184k", 2140 -> "2.1k", 950 -> "950" */
export function tokens(n: number): string {
  if (n >= 1_000_000) return `${(n / 1_000_000).toFixed(n >= 10_000_000 ? 0 : 1)}M`
  if (n >= 10_000) return `${Math.round(n / 1000)}k`
  if (n >= 1000) return `${(n / 1000).toFixed(1)}k`
  return String(n)
}

/** Costs under a cent still show something useful. */
export function cost(usd: number): string {
  if (usd === 0) return '$0.00'
  if (usd < 0.01) return '< $0.01'
  return `$${usd.toFixed(2)}`
}

export const STAGE_NAMES: Record<string, string> = {
  plan: 'Plan',
  research: 'Research',
  writing: 'Writing',
  review: 'Review',
  publish: 'Publish',
  other: 'Other',
}

export const PROVIDER_NAMES: Record<string, string> = {
  gemini: 'Google Gemini',
  cerebras: 'Cerebras',
  openai: 'OpenAI',
  anthropic: 'Claude',
}

/** "≈ $0.46", or "≈ $0.46+" when some pictures have no known price */
export const approxCost = (usd: number, partial: boolean) => `≈ ${cost(usd)}${partial ? '+' : ''}`