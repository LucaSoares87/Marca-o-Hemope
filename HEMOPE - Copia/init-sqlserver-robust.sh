#!/bin/bash
# init-sqlserver-robust.sh - Script robusto para inicialização do SQL Server
# Este script garante que o SQL Server seja inicializado corretamente e o banco configurado

set -euo pipefail  # Modo rigoroso: sai em qualquer erro

# Configurações
readonly SCRIPT_NAME="$(basename "$0")"
readonly LOG_FILE="/var/log/sqlserver-init.log"
readonly TIMEOUT_STARTUP=180
readonly TIMEOUT_QUERY=30
readonly RETRY_INTERVAL=3
readonly MAX_RETRIES=$((TIMEOUT_STARTUP / RETRY_INTERVAL))

# Cores para logs
readonly RED='\033[0;31m'
readonly GREEN='\033[0;32m'
readonly YELLOW='\033[1;33m'
readonly BLUE='\033[0;34m'
readonly NC='\033[0m' # No Color

# Função de logging melhorada
log() {
    local level="$1"
    shift
    local message="$*"
    local timestamp=$(date '+%Y-%m-%d %H:%M:%S')
    
    case "$level" in
        "INFO")  echo -e "${BLUE}[INFO]${NC}  [$timestamp] $message" | tee -a "$LOG_FILE" ;;
        "WARN")  echo -e "${YELLOW}[WARN]${NC}  [$timestamp] $message" | tee -a "$LOG_FILE" ;;
        "ERROR") echo -e "${RED}[ERROR]${NC} [$timestamp] $message" | tee -a "$LOG_FILE" ;;
        "SUCCESS") echo -e "${GREEN}[SUCCESS]${NC} [$timestamp] $message" | tee -a "$LOG_FILE" ;;
    esac
}

# Função para limpeza em caso de erro
cleanup() {
    local exit_code=$?
    if [ $exit_code -ne 0 ]; then
        log "ERROR" "Script falhou com código de saída: $exit_code"
        log "ERROR" "Verificar logs em: $LOG_FILE"
    fi
    exit $exit_code
}

# Configurar trap para limpeza
trap cleanup EXIT

# Função para verificar se SQL Server está rodando
is_sqlserver_running() {
    pgrep -f sqlservr > /dev/null 2>&1
}

# Função para testar conectividade
test_connection() {
    local max_attempts=3
    local attempt=1
    
    while [ $attempt -le $max_attempts ]; do
        if /opt/mssql-tools/bin/sqlcmd \
            -S localhost \
            -U sa \
            -P "$MSSQL_SA_PASSWORD" \
            -Q "SELECT 1 as test" \
            -h -1 \
            -W \
            -b \
            -t "$TIMEOUT_QUERY" \
            > /dev/null 2>&1; then
            return 0
        fi
        
        log "WARN" "Tentativa de conexão $attempt/$max_attempts falhou"
        attempt=$((attempt + 1))
        [ $attempt -le $max_attempts ] && sleep 2
    done
    
    return 1
}

# Função para executar script SQL com retry
execute_sql_script() {
    local script_path="$1"
    local max_attempts=3
    local attempt=1
    
    if [ ! -f "$script_path" ]; then
        log "WARN" "Script SQL não encontrado: $script_path"
        return 0
    fi
    
    log "INFO" "Executando script SQL: $script_path"
    
    while [ $attempt -le $max_attempts ]; do
        if /opt/mssql-tools/bin/sqlcmd \
            -S localhost \
            -U sa \
            -P "$MSSQL_SA_PASSWORD" \
            -i "$script_path" \
            -t "$TIMEOUT_QUERY" \
            >> "$LOG_FILE" 2>&1; then
            log "SUCCESS" "Script SQL executado com sucesso: $script_path"
            return 0
        fi
        
        log "WARN" "Tentativa $attempt/$max_attempts de executar script falhou"
        attempt=$((attempt + 1))
        [ $attempt -le $max_attempts ] && sleep 5
    done
    
    log "ERROR" "Falha ao executar script SQL após $max_attempts tentativas: $script_path"
    return 1
}

# Função principal de inicialização
main() {
    log "INFO" "=== Iniciando $SCRIPT_NAME ==="
    log "INFO" "Configurações:"
    log "INFO" "  - Timeout de inicialização: ${TIMEOUT_STARTUP}s"
    log "INFO" "  - Timeout de query: ${TIMEOUT_QUERY}s"
    log "INFO" "  - Intervalo entre tentativas: ${RETRY_INTERVAL}s"
    log "INFO" "  - Máximo de tentativas: $MAX_RETRIES"
    
    # Verificar variáveis obrigatórias
    if [ -z "${MSSQL_SA_PASSWORD:-}" ]; then
        log "ERROR" "Variável MSSQL_SA_PASSWORD não definida"
        exit 1
    fi
    
    # Iniciar SQL Server
    log "INFO" "Iniciando SQL Server..."
    /opt/mssql/bin/sqlservr &
    local sqlserver_pid=$!
    
    log "INFO" "SQL Server iniciado com PID: $sqlserver_pid"
    
    # Aguardar SQL Server ficar disponível
    log "INFO" "Aguardando SQL Server ficar disponível..."
    local attempt=1
    
    while [ $attempt -le $MAX_RETRIES ]; do
        if is_sqlserver_running && test_connection; then
            log "SUCCESS" "SQL Server está pronto! (tentativa $attempt/$MAX_RETRIES)"
            break
        fi
        
        if ! is_sqlserver_running; then
            log "ERROR" "Processo SQL Server não está rodando"
            exit 1
        fi
        
        log "INFO" "Aguardando... (tentativa $attempt/$MAX_RETRIES)"
        sleep $RETRY_INTERVAL
        attempt=$((attempt + 1))
    done
    
    if [ $attempt -gt $MAX_RETRIES ]; then
        log "ERROR" "Timeout: SQL Server não ficou disponível em ${TIMEOUT_STARTUP}s"
        exit 1
    fi
    
    # Executar scripts de inicialização
    log "INFO" "Executando scripts de inicialização..."
    
    # Script principal de inicialização
    if [ -f "/init-db.sql" ]; then
        execute_sql_script "/init-db.sql" || log "ERROR" "Falha ao executar script principal"
    fi
    
    # Scripts adicionais no diretório
    if [ -d "/docker-entrypoint-initdb.d" ]; then
        for script in /docker-entrypoint-initdb.d/*.sql; do
            [ -f "$script" ] && execute_sql_script "$script"
        done
    fi
    
    log "SUCCESS" "=== SQL Server inicializado com sucesso ==="
    log "INFO" "Mantendo SQL Server rodando... (PID: $sqlserver_pid)"
    
    # Manter processo rodando e monitorar saúde
    while kill -0 $sqlserver_pid 2>/dev/null; do
        sleep 30
        if ! test_connection; then
            log "WARN" "Perda de conectividade detectada, tentando reconectar..."
            sleep 10
        fi
    done
    
    log "ERROR" "Processo SQL Server terminou inesperadamente"
    exit 1
}

# Executar função principal
main "$@"