EVALUATE_BLOG_PROMPT = """You are a strict editor. Review the blog post against the research
notes it was written from.

Score from 0.0 to 1.0. Deduct for: claims not supported by the notes, contradictory or confusing
figures, wrong or missing citation numbers, research process leaking into the text ("the sources
say"), repetition, weak structure, filler, or sections that don't match their purpose.

Blog post:
{body}

Research notes (the only allowed source of facts):
{notes}

Give the score and a list of at most 5 concrete issues to fix (an empty list if there are none)."""

REVISE_SELECTION_PROMPT = """You are editing one passage of a blog post.

Whole blog (for context):
{body}

Passage to rewrite:
{passage}

User's instruction: {comment}

Research notes, if the instruction needs more facts:
{notes}

SOURCES you may cite:
{source_list}

Return ONLY the replacement text for the passage, in Markdown, ready to drop into its place.
Keep its role in the post. Cite with [n] numbers from SOURCES (plain ASCII brackets, one number
per bracket). Never invent facts."""

REVISE_FULL_PROMPT = """You are revising a blog post.

Current blog (Markdown):
{body}

Instruction: {instruction}

Research notes:
{notes}

SOURCES you may cite:
{source_list}

Return the COMPLETE revised blog in Markdown, starting with the "# Title" line. Change only what
the instruction requires and keep everything else as is. Keep [[IMAGE: ...]] slots where they are
unless the instruction says otherwise. Cite with [n] numbers from SOURCES (plain ASCII brackets,
one number per bracket). No references list and no URLs. Use only facts from the current text
and the notes."""