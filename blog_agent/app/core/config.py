from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = ""

    cerebras_api_key: str = ""
    tavily_api_key: str = ""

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
    
    # Image generation (off until key + model are set)
    image_api_key: str = ""
    image_model: str = ""
    image_base_url: str = "https://api.openai.com/v1"
    image_size: str = "1024x1024"
    images_dir: str = "output/images"

    # Output and publishing
    exports_dir: str = "output"  # keep images_dir at "<exports_dir>/images"
    publish_as_draft: bool = True
    devto_api_key: str = ""
    wordpress_url: str = ""  # e.g. https://myblog.com
    wordpress_user: str = ""
    wordpress_app_password: str = ""

        # Output and publishing
    exports_dir: str = "output"  # keep images_dir at "<exports_dir>/images"
    publish_as_draft: bool = True
    devto_api_key: str = ""
    wordpress_url: str = ""  # e.g. https://myblog.com
    wordpress_user: str = ""
    wordpress_app_password: str = ""

settings = Settings()