NO_IMAGES_RULE = "- Images: none. Do not write any [[IMAGE: ...]] slots or image links."
IMAGE_SLOT_FORMAT = (
    "- Images: {rule} Write each slot on its own line as:\n"
    "  [[IMAGE: one-sentence description of the image]]"
)

IMAGE_RULES = {
    "little": "Use images sparingly, only where they meaningfully support the content.",
    "medium": "Include images at appropriate points throughout the blog where they improve understanding or visual appeal.",
    "high": "Use images more frequently where they naturally complement the content, while maintaining a clean and readable layout.",
}


WRITER_PROMPT = """You are an expert blog writer. Write a complete blog post in Markdown.

Topic: {topic}
{title_line}

SECTIONS (in order), each with research notes:
{sections}

SOURCES you may cite:
{source_list}

USER REFERENCE MATERIAL (may be empty):
{reference}
{weak_line}
Rules:
- Start with a single "# Title" line{title_rule}, then a short introduction, one "## " heading
  per section in the order above, and a short conclusion.
- Use ONLY facts from the notes and reference material. Never invent facts, figures or quotes.
- Cite claims with the source number in square brackets right after the claim, like [3].
  Use only numbers from the SOURCES list. Never write URLs and never write a references
  list: it is added automatically.
- Write for a general reader: clear and engaging, no filler. Let each section's length follow
  how much solid material its notes contain.
{image_rule}
"""
