import redis
import logging
from app.core.config import settings  # Importa a instância de Settings

logger = logging.getLogger(__name__)

redis_client = None


def get_redis_client():
    """Retorna a instância do cliente Redis."""
    global redis_client
    if redis_client is None:
        try:
            redis_client = redis.StrictRedis(
                host=settings.REDIS_HOST,
                port=settings.REDIS_PORT,
                db=settings.REDIS_DB,
                decode_responses=True  # Decodifica as respostas para strings UTF-8
            )
            test_redis_connection()  # Testa a conexão ao inicializar
        except Exception as e:
            logger.error(f"Erro ao inicializar cliente Redis: {e}")
            redis_client = None  # Garante que o cliente é None em caso de falha
    return redis_client


def test_redis_connection():
    """Testa a conectividade com o Redis."""
    client = get_redis_client()
    if client:
        try:
            client.ping()
            logger.info("✓ Conexão com Redis estabelecida com sucesso!")
            return True
        except redis.exceptions.ConnectionError as e:
            logger.error(f"✗ Falha na conexão com Redis: {e}")
            return False
        except Exception as e:
            logger.error(f"✗ Erro inesperado ao testar conexão Redis: {e}")
            return False
    return False


# Exemplo de uso (opcional, para testes ou funcionalidades de cache)
def set_cache(key: str, value: str, ex: int = 3600):
    client = get_redis_client()
    if client:
        try:
            client.set(key, value, ex=ex)
            logger.debug(f"Cache set for key: {key}")
        except Exception as e:
            logger.warning(f"Não foi possível setar cache para {key}: {e}")


def get_cache(key: str):
    client = get_redis_client()
    if client:
        try:
            value = client.get(key)
            logger.debug(f"Cache get for key: {key}")
            return value
        except Exception as e:
            logger.warning(f"Não foi possível obter cache para {key}: {e}")
    return None
