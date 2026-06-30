import os

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    openai_api_key: str = ""

    langchain_tracing_v2: bool = False
    langchain_api_key: str = ""
    langchain_project: str = "agriassist-tn"

    # App
    app_env: str = "development"


settings = Settings()

# pydantic-settings parses .env into this object's fields only -- it does
# NOT export them to os.environ. LangSmith's tracing hooks (used by every
# langchain_openai.ChatOpenAI call, and by langsmith.wrappers.wrap_openai)
# read LANGCHAIN_*/LANGSMITH_* straight from os.environ, so without this
# block LANGCHAIN_TRACING_V2=true in .env silently does nothing and no
# traces are ever sent. This is the one place every module that needs
# tracing already imports (`from backend.config import settings`), so
# exporting here guarantees it happens before any LLM/embedding call.
if settings.langchain_tracing_v2:
    os.environ["LANGCHAIN_TRACING_V2"] = "true"
    os.environ["LANGCHAIN_API_KEY"] = settings.langchain_api_key
    os.environ["LANGCHAIN_PROJECT"] = settings.langchain_project
else:
    os.environ["LANGCHAIN_TRACING_V2"] = "false"
