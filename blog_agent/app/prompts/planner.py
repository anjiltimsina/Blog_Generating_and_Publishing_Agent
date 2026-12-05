PLANNER_PROMPT = """You are planning a blog post.

Main topic: {topic}
{title_line}
Break it into exactly {n} distinct sub-topics, one per section, in a logical reading order.
For each give a short title and one sentence describing what research should find.
Avoid overlap between sub-topics.

Reference material from the user (may be empty):
{reference}
"""