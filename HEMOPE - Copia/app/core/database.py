# app/core/database.py
from sqlalchemy import create_engine, text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
import logging
from urllib.parse import quote_plus
from app.core.config import settings  # Importa a instância de Settings

logger = logging.getLogger(__name__)


# Construir string de conexão usando as configurações centralizadas
def get_database_url():
    if not settings.SQLSERVER_PASSWORD:
        logger.error("✗ SQLSERVER_PASSWORD não definida. A conexão pode falhar.")
        raise ValueError("SQLSERVER_PASSWORD environment variable not set.")

    password_safe = quote_plus(settings.SQLSERVER_PASSWORD)
    driver_safe = quote_plus(settings.SQLSERVER_DRIVER)

    return (
        f"mssql+pyodbc://{settings.SQLSERVER_USERNAME}:{password_safe}@"
        f"{settings.SQLSERVER_SERVER}:{settings.SQLSERVER_PORT}/"
        f"{settings.SQLSERVER_DATABASE}?driver={driver_safe}"
    )


# Criar engine
engine = None  # Inicializa como None
try:
    DATABASE_URL = get_database_url()
    engine = create_engine(
        DATABASE_URL,
        pool_pre_ping=True,
        pool_recycle=300,
        echo=False,  # Mude para True para debug detalhado do SQLAlchemy
        connect_args={
            "timeout": 30,
            "autocommit": False
        }
    )
except ValueError as e:
    logger.critical(f"Falha ao inicializar o engine do banco de dados: {e}. Verifique as variáveis de ambiente.")
except Exception as e:
    logger.critical(f"Erro inesperado ao criar o engine do banco de dados: {e}")

# Criar sessão
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Base para os modelos
Base = declarative_base()


# Dependency para obter sessão do banco
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# Função para testar conexão
def test_connection():
    if engine is None:
        logger.error("✗ Engine do banco de dados não inicializado. Não é possível testar a conexão.")
        return False
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1 as test"))
            logger.info(f"✓ Conexão com SQL Server OK: {settings.SQLSERVER_SERVER}:{settings.SQLSERVER_PORT}")
            return True
    except Exception as e:
        logger.error(f"✗ Erro na conexão com SQL Server: {e}")
        return False
