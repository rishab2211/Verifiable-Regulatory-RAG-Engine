from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Each field is read from the environment variable of the same name, or from .env."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str
    llm_base_url: str
    llm_model: str
    judge_model: str = "gemma-4-26b-a4b-it"  # a different model family form llm_model, so different blind spots
    llm_api_key: str = ""
    refusal_threshold: float = -6.0   # tuned on the tuning set: refuses no answerable question
    default_tenant: str = "demo"  # used by scripts and evals; a real API would take it from the login



settings = Settings()
