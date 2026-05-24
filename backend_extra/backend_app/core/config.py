from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    SUPABASE_URL: str
    SUPABASE_KEY: str
    GOOGLE_API_KEY: str
    GEMINI_API_KEY: str
    MISTRAL_API_KEY: str
    WEATHER_API_KEY: str
    MISTRAL_API_KEYS: str

    class Config:
        env_file = ".env"

settings = Settings()
