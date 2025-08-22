import os
from pydantic_settings import BaseSettings, SettingsConfigDict
import logging

logger = logging.getLogger(__name__)


class Settings(BaseSettings):
    # Configuração para carregar do .env
    model_config = SettingsConfigDict(env_file='.env', extra='ignore')

    # SQL Server
    SQLSERVER_SERVER: str
    SQLSERVER_PORT: str = "1433"
    SQLSERVER_DATABASE: str
    SQLSERVER_USERNAME: str
    SQLSERVER_PASSWORD: str  # Já é a senha "RAW" do .env

    SQLSERVER_DRIVER: str = "ODBC Driver 17 for SQL Server"

    # SMTP
    SMTP_SERVER: str
    SMTP_PORT: int = 587
    EMAIL_USER: str
    EMAIL_PASSWORD: str

    # Redis
    REDIS_HOST: str = "redis_cache"  # Nome do serviço no docker-compose
    REDIS_PORT: int = 6379
    REDIS_DB: int = 0

    # FastAPI/Gerais
    PYTHONPATH: str = "/app"
    DEBUG: bool = False  # Pydantic Settings converte automaticamente 'true'/'false' para bool


# Instância única das configurações
settings = Settings()

# Bloco de debug (opcional, pode ser removido em produção)
if __name__ == "__main__":
    logger.info("🔍 DEBUG - Configuração de Conexão")
    logger.info("=" * 50)
    for key, value in settings.model_dump().items():
        if "PASSWORD" in key.upper():
            logger.info(f"   {key}: {'*' * len(value)}")
        else:
            logger.info(f"   {key}: {value}")
