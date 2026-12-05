from enum import Enum

from pydantic import BaseModel, Field

class ImageDensity(str, Enum):
    little = "little"
    medium = "medium"
    high = "high"

class RunStatus(str, Enum):
    running = "running"
    waiting_for_approval = "waiting_for_approval"  # sub-topics or draft review
    completed = "completed"
    aborted = "aborted"

class Source(BaseModel):
    url: str
    title: str = ""

class ResearchDepth(str, Enum):
    low = "low"
    medium = "medium"
    high = "high"


class BlogRequest(BaseModel):
    """What the user submits to start a run."""

    topic: str
    title: str | None = None
    num_sections: int = Field(default=5, ge=1, le=10)
    image_density: ImageDensity = ImageDensity.medium
    reference_urls: list[str] = []
    search_keywords: list[str] = []
    research_depth: ResearchDepth = ResearchDepth.medium

class SubTopic(BaseModel):
    id: str
    title: str
    description: str = ""
    keywords: list[str] = []

class ResearchResult(BaseModel):
    """Output of one parallel worker. Self-contained, so retries are per sub-topic."""

    sub_topic_id: str
    content: str = ""            # notes with local [n] citations
    sources: list[Source] = []   # [n] refers to position n in this list
    quality_score: float = 0.0
    attempts: int = 0
    queries: list[str] = []      # every query tried (handy for debugging)

class HumanFeedback(BaseModel):
    """Review feedback: a selected portion + comment, or a free prompt."""

    selected_text: str | None = None
    comment: str

class PlannedTopic(BaseModel):
    """What the planner LLM returns. Ids are added by code, never by the model."""

    title: str
    description: str


class SubTopicPlan(BaseModel):
    topics: list[PlannedTopic]

class SearchQuery(BaseModel):
    query: str


class Verdict(BaseModel):
    score: float = Field(ge=0, le=1)
    feedback: str

class BlogVerdict(BaseModel):
    score: float = Field(ge=0, le=1)
    issues: list[str] = []  # concrete problems to fix, at most 5


class ReviewAction(str, Enum):
    approve = "approve"
    edit_selection = "edit_selection"
    edit_prompt = "edit_prompt"


class ReviewDecision(BaseModel):
    """What the user sends back when resuming a review pause."""

    action: ReviewAction
    selected_text: str | None = None  # copied from the Markdown view
    comment: str = ""