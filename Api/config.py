from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str
    thalamus_db_schema: str = "thalamus_schema"
    qdrant_host: str = "qdrant"
    qdrant_port: int = 6333

    model_config = {"env_file": ".env"}


settings = Settings()
