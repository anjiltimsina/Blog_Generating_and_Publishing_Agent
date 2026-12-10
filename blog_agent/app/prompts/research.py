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


EVALUATE_PROMPT = """You review research notes that a writer will use for one section of a blog.
Score them from 0.0 to 1.0 against the sub-topic below.

Sub-topic: {title}: {description}

Scale (pick the closest anchor, then adjust by at most 0.05):
- 0.9: covers the whole sub-topic with several specific, cited points. A writer
  could draft a strong section from these notes alone.
- 0.7: relevant and mostly specific, with citations. Small gaps, but a writer
  could draft a solid section.
- 0.5: relevant but mostly general statements, few specifics, or a key part of
  the sub-topic is missing.
- 0.3: thin, mostly off-topic, or largely uncited.
- 0.1: empty, or says the results did not contain useful information.

What counts as specific: figures, dates, named places, organisations, projects
or programmes, concrete examples, and direct findings from a source. Do NOT
lower the score only because there are few numbers; some sub-topics (social
effects, community stories) are naturally described through examples instead.

Notes:
{notes}

Give the score, and one sentence on the single most important thing that is
missing or weak (this guides the next search query)."""

GLOBAL_KEYWORD_LINE = """The user's general keywords for the whole blog: {keywords}
Use them only where they fit THIS sub-topic; don't force them in."""

TOPIC_KEYWORD_LINE = """The user wants these keywords for this sub-topic: {keywords}
Keep their intent: fix, combine and sharpen them, but don't drop them."""