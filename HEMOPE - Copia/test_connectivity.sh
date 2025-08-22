#!/bin/bash
# test_connectivity.sh - Testa conectividade com SQL Server

echo "🔍 Testando Conectividade com SQL Server"
echo "========================================"

# Carrega variáveis de ambiente, se existirem em .env
if [ -f .env ]; then
    export $(cat .env | grep -v '^#' | xargs)
fi

# Define variáveis do SQL Server a partir do ambiente ou padrões
SQLSERVER_SERVER=${SQLSERVER_SERVER:-host.docker.internal}
SQLSERVER_PORT=${SQLSERVER_PORT:-1433}
SQLSERVER_DATABASE=${SQLSERVER_DATABASE:-sistema_doacao}
SQLSERVER_USERNAME=${SQLSERVER_USERNAME:-sa}
SQLSERVER_PASSWORD=${SQLSERVER_PASSWORD:-SuaSenhaAqui}
SQLSERVER_DRIVER=${SQLSERVER_DRIVER:-ODBC Driver 17 for SQL Server}

echo "📋 Servidor: $SQLSERVER_SERVER"
echo "📋 Porta: $SQLSERVER_PORT"
echo "📋 Banco de Dados: $SQLSERVER_DATABASE"
echo "📋 Usuário: $SQLSERVER_USERNAME"
echo "📋 Driver: $SQLSERVER_DRIVER"

# Teste 1: Ping
echo "🏓 Teste 1 - Ping"
# O comando `ping` é útil para verificar a acessibilidade da máquina, mas não da porta específica.
ping -c 3 $SQLSERVER_SERVER || echo "❌ Ping para $SQLSERVER_SERVER falhou"

# Teste 2: Conectividade TCP na porta do SQL Server
echo "🔌 Teste 2 - Porta TCP $SQLSERVER_PORT no $SQLSERVER_SERVER"
# O comando `timeout` é usado para limitar o tempo de espera da conexão.
# O `bash -c "</dev/tcp/$SQLSERVER_SERVER/$SQLSERVER_PORT"` tenta abrir um socket TCP.
timeout 5 bash -c "</dev/tcp/$SQLSERVER_SERVER/$SQLSERVER_PORT" 2>/dev/null && echo "✅ Porta $SQLSERVER_PORT aberta em $SQLSERVER_SERVER" || echo "❌ Porta $SQLSERVER_PORT inacessível em $SQLSERVER_SERVER"

# Teste 3: Conexão SQL Server usando pyodbc (Python)
echo "📦 Teste 3 - Conexão SQL Server via pyodbc"
python3 -c "
import os
import pyodbc
from urllib.parse import quote_plus
import sys

# Pega as variáveis de ambiente ou usa padrões (deve ser consistente com database.py)
SQLSERVER_SERVER = os.getenv('SQLSERVER_SERVER', 'host.docker.internal')
SQLSERVER_PORT = os.getenv('SQLSERVER_PORT', '1433')
SQLSERVER_DATABASE = os.getenv('SQLSERVER_DATABASE', 'sistema_doacao')
SQLSERVER_USERNAME = os.getenv('SQLSERVER_USERNAME', 'sa')
SQLSERVER_PASSWORD = os.getenv('SQLSERVER_PASSWORD', 'SuaSenhaAqui')
SQLSERVER_DRIVER = os.getenv('SQLSERVER_DRIVER', 'ODBC Driver 17 for SQL Server')

conn_str = (
    f'DRIVER={quote_plus(SQLSERVER_DRIVER)};'
    f'SERVER={SQLSERVER_SERVER},{SQLSERVER_PORT};'
    f'DATABASE={SQLSERVER_DATABASE};'
    f'UID={SQLSERVER_USERNAME};'
    f'PWD={SQLSERVER_PASSWORD};'
    f'Encrypt=no;' # ou yes, dependendo da configuração do SQL Server
    f'TrustServerCertificate=yes;' # Necessário se Encrypt=yes e você não tem um certificado CA
)

try:
    print(f'Tentando conectar com: SERVER={SQLSERVER_SERVER},{SQLSERVER_PORT};DATABASE={SQLSERVER_DATABASE};UID={SQLSERVER_USERNAME};...')
    conn = pyodbc.connect(conn_str, timeout=10) # Adiciona timeout para a conexão
    cursor = conn.cursor()
    cursor.execute('SELECT 1 as test')
    result = cursor.fetchone()
    if result and result[0] == 1:
        print('✅ Conexão SQL Server bem-sucedida e consulta de teste executada!')
    else:
        print('⚠️ Conexão SQL Server bem-sucedida, mas consulta de teste retornou resultado inesperado.')
    conn.close()
except pyodbc.Error as ex:
    sqlstate = ex.args[0]
    if sqlstate == '08001':
        print(f'❌ Erro de conexão com SQL Server: Falha de comunicação de rede ou o servidor não está acessível. Detalhes: {ex}')
    elif sqlstate == '28000':
        print(f'❌ Erro de conexão com SQL Server: Credenciais inválidas (usuário/senha). Detalhes: {ex}')
    else:
        print(f'❌ Erro geral de conexão com SQL Server: {ex}')
    print(f'String de Conexão Usada (sem senha): DRIVER={quote_plus(SQLSERVER_DRIVER)};SERVER={SQLSERVER_SERVER},{SQLSERVER_PORT};DATABASE={SQLSERVER_DATABASE};UID={SQLSERVER_USERNAME};...')
    sys.exit(1) # Sai com erro para indicar falha
except Exception as e:
    print(f'❌ Erro inesperado ao tentar conectar ao SQL Server: {e}')
    sys.exit(1) # Sai com erro para indicar falha
"