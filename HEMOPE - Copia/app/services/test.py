import redis

# Conectar ao Redis
r = redis.Redis(host='localhost', port=6379, db=0)

# Testar conexão
try:
    r.ping()
    print("Conexão com Redis bem-sucedida!")
except redis.ConnectionError:
    print("Erro ao conectar com Redis")