from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "postgresql+asyncpg://nps_user:nps_password@postgres:5432/nps_db"
    ozon_client_id: str = ""
    ozon_api_key: str = ""
    ozon_api_base_url: str = "https://api-seller.ozon.ru"

    class Config:
        env_file = ".env"


settings = Settings()
