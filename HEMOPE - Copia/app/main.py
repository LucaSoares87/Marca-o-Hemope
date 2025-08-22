# app/main.py
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException, status
from app.routers import doadores, resultados
from app.core.database import engine, Base, test_connection
from app.models import models  # Necessário para database.Base.metadata.create_all
from app.services.redis_client import test_redis_connection  # Importa a função de teste do Redis
import logging

# Configurar logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Gerencia o ciclo de vida da aplicação"""
    # Startup
    logger.info("🚀 Iniciando Sistema de Doação de Sangue...")

    # Testar conexão com SQL Server e criar tabelas
    if test_connection():
        logger.info("✓ Conexão com SQL Server estabelecida")
        try:
            # Cria tabelas se não existirem
            Base.metadata.create_all(bind=engine)
            logger.info("✓ Tabelas criadas/verificadas no banco de dados")
        except Exception as e:
            logger.error(f"✗ Erro ao criar tabelas: {e}")
            raise e  # Levanta a exceção para impedir que a aplicação inicie sem DB
    else:
        logger.error("✗ Falha na conexão com SQL Server. A aplicação não pode iniciar.")
        raise HTTPException(status_code=500, detail="Erro de conexão com banco de dados")

    # Testar conexão com Redis
    if not test_redis_connection():
        logger.warning(
            "⚠️ Redis não conectado ou falhou na conexão. Funcionalidades de cache podem estar desabilitadas.")
    else:
        logger.info("✓ Conectado ao Redis.")

    yield

    # Shutdown
    logger.info("🔄 Encerrando Sistema de Doação de Sangue...")
    if engine:
        engine.dispose()  # Garante que as conexões do SQLAlchemy sejam fechadas
        logger.info("✓ Conexões do SQLAlchemy fechadas.")


# Criar aplicação FastAPI
app = FastAPI(
    title="Sistema de Doação de Sangue",
    description="API para gerenciar doadores e resultados de exames pós-doação.",
    version="1.0.0",
    lifespan=lifespan
)


# Rota raiz
@app.get("/")
async def root():
    return {
        "message": "Sistema de Doação de Sangue API",
        "version": "1.0.0",
        "status": "online"
    }


# Rota de health check
@app.get("/health")
async def health_check():
    db_status = "disconnected"
    redis_status = "disconnected"

    try:
        if test_connection():
            db_status = "connected"
    except Exception as e:
        logger.error(f"Health check do DB falhou: {e}")

    try:
        if test_redis_connection():
            redis_status = "connected"
    except Exception as e:
        logger.error(f"Health check do Redis falhou: {e}")

    overall_status = "healthy" if db_status == "connected" and redis_status == "connected" else "unhealthy"
    if overall_status == "unhealthy":
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={"status": overall_status, "database": db_status, "redis": redis_status,
                    "service": "Sistema de Doação de Sangue"}
        )
    return {
        "status": overall_status,
        "database": db_status,
        "redis": redis_status,
        "service": "Sistema de Doação de Sangue"
    }


# Incluir routers
app.include_router(doadores.router, prefix="/doadores", tags=["Doadores"])
app.include_router(resultados.router, prefix="/resultados", tags=["Resultados"])
