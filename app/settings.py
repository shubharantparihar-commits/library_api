from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    secret_key: str
    database_url: str = "sqlite:///library_api.db"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30


settings = Settings()
