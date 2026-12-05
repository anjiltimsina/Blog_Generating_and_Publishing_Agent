QUERY_PROMPT = """Write ONE web search query (max 10 words) to research this blog sub-topic.

Main topic: {topic}
Sub-topic: {title}: {description}
{keyword_line}
Rules: use plain keywords a search engine handles well. Do NOT add numbers,
percentages or years unless the user's keywords contain them.
{retry_hint}"""

RETRY_HINT = """
A previous query ("{query}") gave weak results. Problem: {feedback}
Write a clearly different query: a broader or different angle, fewer words,
and still no invented figures."""


REFINE_PROMPT = """Write research notes for a blog section using ONLY the search results below.

Sub-topic: {title}: {description}

Rules:
- Bullet points of concrete facts, figures, dates and names.
- After each fact add the number of the result it came from, like [2].
  Use plain ASCII square brackets, one number per bracket, e.g. [2][3], never 【2】.
- Never invent facts or sources. If the results lack something, say so.

Search results:
{results}"""


EVALUATE_PROMPT = """Score these research notes from 0.0 to 1.0 for the sub-topic below.
Good notes are relevant, specific (facts, figures) and cite their sources.

Sub-topic: {title}: {description}

Notes:
{notes}

Give the score and one sentence on what is missing or weak."""

GLOBAL_KEYWORD_LINE = """The user's general keywords for the whole blog: {keywords}
Use them only where they fit THIS sub-topic; don't force them in."""

TOPIC_KEYWORD_LINE = """The user wants these keywords for this sub-topic: {keywords}
Keep their intent: fix, combine and sharpen them, but don't drop them."""