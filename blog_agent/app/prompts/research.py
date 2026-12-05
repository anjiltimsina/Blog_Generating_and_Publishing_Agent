QUERY_PROMPT = """Write ONE web search query (max 12 words) to research this blog sub-topic.

Main topic: {topic}
Sub-topic: {title}: {description}
{retry_hint}"""


RETRY_HINT = """
A previous query ("{query}") gave weak results. Problem: {feedback}
Write a clearly different query."""


REFINE_PROMPT = """Write research notes for a blog section using ONLY the search results below.

Sub-topic: {title}: {description}

Rules:
- Bullet points of concrete facts, figures, dates and names.
- After each fact add the number of the result it came from, like [2].
- Never invent facts or sources. If the results lack something, say so.

Search results:
{results}"""


EVALUATE_PROMPT = """Score these research notes from 0.0 to 1.0 for the sub-topic below.
Good notes are relevant, specific (facts, figures) and cite their sources.

Sub-topic: {title}: {description}

Notes:
{notes}

Give the score and one sentence on what is missing or weak."""
