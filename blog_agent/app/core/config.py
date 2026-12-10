from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Database (repr=False keeps secrets out of tracebacks and logs)
    database_url: str = Field(
        default="postgresql+psycopg://blog:blog@localhost:5432/blog_agent", repr=False
    )

    @property
    def psycopg_url(self) -> str:
        """Same database in the plain form psycopg (and LangGraph) expect."""
        return self.database_url.replace("postgresql+psycopg://", "postgresql://", 1)

    # API keys
    cerebras_api_key: str = Field(default="", repr=False)
    tavily_api_key: str = Field(default="", repr=False)

    # Model IDs by role
    fast_model: str = ""
    strong_model: str = ""
    worker_model: str = ""
    evaluator_model: str = ""

    # Blog defaults
    default_num_sections: int = 5

    # Loop limits and quality bars from the flowchart
    max_research_loops: int = 3
    max_review_loops: int = 3
    research_quality_threshold: float = 0.7
    final_quality_threshold: float = 0.8

    # Reference processing limits
    max_chars_per_reference: int = 15000
    max_reference_total_chars: int = 40000

    # Research concurrency (keeps us under provider rate limits)
    max_parallel_workers: int = 4
    # Retries for each external call inside a research attempt (LLM, search)
    research_call_retries: int = 2
    research_retry_wait_seconds: float = 2.0

    # Image generation (off until key + model are set)
    image_api_key: str = Field(default="", repr=False)
    image_model: str = ""
    image_base_url: str = "https://api.openai.com/v1"
    image_size: str = "1024x1024"
    images_dir: str = "output/images"

    # Output and publishing
    exports_dir: str = "output"  # keep images_dir at "<exports_dir>/images"
    # Publishing credentials are per user now (see app/services/integrations.py)

    # Authentication
    jwt_secret: str = Field(default="", repr=False)
    access_token_minutes: int = 60
    allow_registration: bool = True
    # "Continue with Google": the OAuth client ID from Google Cloud (empty = button hidden)
    google_client_id: str = ""
    allow_google_signup: bool = True  # a Google account with no user here gets one
    # Encrypts users' publishing credentials. Changing it disconnects every account.
    encryption_key: str = Field(default="", repr=False)
    max_runs_per_day: int = 5  # per user: every run costs LLM and search credits

    # Browser origins allowed to call the API, comma-separated. Empty = none.
    cors_origins: str = ""


settings = Settings()