from enum import Enum

from pydantic import BaseModel, Field, field_validator, model_validator
from app.core.config import settings


class ImageDensity(str, Enum):
    none = "none"  # text only
    little = "little"
    medium = "medium"
    high = "high"

class ResearchDepth(str, Enum):
    low = "low"
    medium = "medium"
    high = "high"


class RunStatus(str, Enum):
    running = "running"
    waiting_for_approval = "waiting_for_approval"  # sub-topics, draft review or output choice
    completed = "completed"
    aborted = "aborted"
    failed = "failed"


# ---------- starting a run ----------

class BlogRequest(BaseModel):
    """What the user submits to start a run."""

    topic: str = Field(min_length=3, max_length=500)
    title: str | None = Field(default=None, max_length=128)  # dev.to's limit
    num_sections: int = Field(default=settings.default_num_sections, ge=1, le=10)
    image_density: ImageDensity = ImageDensity.medium
    research_depth: ResearchDepth = ResearchDepth.medium
    search_keywords: list[str] = Field(default=[], max_length=10)
    reference_urls: list[str] = Field(default=[], max_length=10)

    @field_validator("reference_urls")
    @classmethod
    def _http_only(cls, urls: list[str]) -> list[str]:
        for url in urls:
            if not url.startswith(("http://", "https://")):
                raise ValueError(f"Not an http(s) URL: {url}")
        return urls


# ---------- planning ----------

class SubTopic(BaseModel):
    id: str
    title: str
    description: str = ""
    keywords: list[str] = []


class PlannedTopic(BaseModel):
    """What the planner LLM returns. Ids are added by code, never by the model."""

    title: str
    description: str


class SubTopicPlan(BaseModel):
    topics: list[PlannedTopic]


# ---------- research ----------

class Source(BaseModel):
    url: str
    title: str = ""


class ResearchResult(BaseModel):
    """Output of one parallel worker. Self-contained, so retries are per sub-topic."""

    sub_topic_id: str
    content: str = ""            # notes with local [n] citations
    sources: list[Source] = []   # [n] refers to position n in this list
    quality_score: float = 0.0
    attempts: int = 0
    queries: list[str] = []      # every query tried (handy for debugging)


class SearchQuery(BaseModel):
    query: str


class Verdict(BaseModel):
    score: float = Field(ge=0, le=1)
    feedback: str


# ---------- review ----------

class BlogVerdict(BaseModel):
    score: float = Field(ge=0, le=1)
    issues: list[str] = []  # concrete problems to fix, at most 5


class ReviewAction(str, Enum):
    approve = "approve"
    edit_selection = "edit_selection"
    edit_prompt = "edit_prompt"
    comments = "comments"

class InlineComment(BaseModel):
    """One highlighted passage and what to change about it."""

    selected_text: str = Field(min_length=1, max_length=5000)
    comment: str = Field(min_length=1, max_length=2000)

class ReviewDecision(BaseModel):
    """Answer to the 'review_blog' question."""

    action: ReviewAction
    selected_text: str | None = None  # copied from the Markdown view
    comment: str = ""
    comments: list[InlineComment] = Field(default=[], max_length=10)

    @model_validator(mode="after")
    def _comments_needed(self):
        if self.action == ReviewAction.comments and not self.comments:
            raise ValueError("Add at least one comment.")
        return self
    


class HumanFeedback(BaseModel):
    selected_text: str | None = None
    comment: str


# ---------- answers to the other questions ----------

class SubTopicEdit(BaseModel):
    title: str
    description: str = ""
    keywords: list[str] = []


class SubTopicsDecision(BaseModel):
    """Answer to 'approve_sub_topics'. Send sub_topics only if the user edited the list."""

    approved: bool = True
    sub_topics: list[SubTopicEdit] | None = None


class OutputDecision(BaseModel):
    """Answer to 'choose_output'. platforms=[] means download only."""

    title: str | None = Field(default=None, max_length=128)  # dev.to's limit
    description: str | None = None
    platforms: list[str] = []
    publish_as_draft: bool = True