from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # API Keys (empty by default so the graph can be imported and tested without keys)
    openai_api_key: SecretStr = Field(default=SecretStr(""), description="OpenAI API Key")
    tavily_api_key: SecretStr = Field(default=SecretStr(""), description="Tavily API Key (Optional)")

    # Model Configurations
    model_name: str = Field(default="gpt-4o", description="Main LLM Model Name")

    # Search Configurations
    max_search_results: int = Field(default=5, description="Max results for search tools")

    # Workflow limits and storage
    max_revisions: int = Field(default=3, description="Compliance checks before the run stops")
    recursion_limit: int = Field(default=40, description="Max graph steps per request")
    checkpoint_db: str = Field(default="checkpoints.sqlite", description="SQLite file for saved threads")
    output_dir: str = Field(default="outputs", description="Folder for final drafts")

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")


settings = Settings()
