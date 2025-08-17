from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import EmailStr

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", case_sensitive=False)

    APP_NAME: str = "MDU Ticketing API"
    APP_ENV: str = "dev"
    APP_HOST: str = "0.0.0.0"
    APP_PORT: int = 8000

    MONGO_URI: str = "mongodb://localhost:27017"
    MONGO_DB: str = "mdu_ticketing"
    ADMIN_EMAIL: str
    ADMIN_PASSWORD: str

    JWT_SECRET: str
    JWT_ALGORITHM: str = "HS256"
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = 120

    EMAIL_FROM: str
    SMTP_HOST: str
    SMTP_PORT: int = 25
    SMTP_USERNAME: str | None = None
    SMTP_PASSWORD: str | None = None
    SMTP_SSL: bool = False

settings = Settings()