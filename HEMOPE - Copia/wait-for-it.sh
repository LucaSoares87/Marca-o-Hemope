#!/bin/sh
# wait-for-it.sh - Versão compatível com Docker (usando /bin/sh)
set -e

# Função para logging
log() {
    echo "[$(date +'%Y-%m-%d %H:%M:%S')] $1"
}

# Função para verificar se netcat está disponível
check_nc() {
    if ! command -v nc >/dev/null 2>&1; then
        log "AVISO: netcat (nc) não está disponível, usando método alternativo"
        return 1
    fi
    return 0
}

# Função para testar conexão TCP sem netcat
test_tcp_connection() {
    local host=$1
    local port=$2
    
    # Usar /dev/tcp se disponível, senão usar timeout + telnet-like
    if (echo >/dev/tcp/$host/$port) 2>/dev/null; then
        return 0
    else
        return 1
    fi
}

# Função principal de espera
wait_for_service() {
    local host=$1
    local port=$2
    local timeout=${3:-60}
    local interval=${4:-2}
    
    log "Aguardando $host:$port ficar disponível..."
    log "Timeout: ${timeout}s, Intervalo: ${interval}s"
    
    local count=0
    local max_attempts=$((timeout / interval))
    
    while [ $count -lt $max_attempts ]; do
        # Tentar com netcat primeiro
        if check_nc && nc -z "$host" "$port" 2>/dev/null; then
            log "✓ $host:$port está disponível!"
            return 0
        elif test_tcp_connection "$host" "$port" 2>/dev/null; then
            log "✓ $host:$port está disponível!"
            return 0
        fi
        
        count=$((count + 1))
        log "Tentativa $count/$max_attempts - $host:$port ainda não disponível..."
        sleep "$interval"
    done
    
    log "✗ TIMEOUT: $host:$port não ficou disponível em ${timeout}s"
    return 1
}

# Parse dos argumentos
if [ $# -lt 1 ]; then
    echo "Uso: $0 HOST:PORT [TIMEOUT] [-- COMANDO...]"
    echo "     $0 HOST PORT [TIMEOUT] [-- COMANDO...]"
    echo ""
    echo "Exemplos:"
    echo "  $0 sqlserver:1433 -- uvicorn app.main:app"  
    echo "  $0 sqlserver 1433 60 -- python app.py"
    exit 1
fi

# Detectar formato HOST:PORT ou HOST PORT
if echo "$1" | grep -q ":"; then
    # Formato HOST:PORT
    HOST=$(echo "$1" | cut -d: -f1)
    PORT=$(echo "$1" | cut -d: -f2)
    shift
    TIMEOUT=60
    
    # Verificar se próximo argumento é timeout numérico
    if [ $# -gt 0 ] && echo "$1" | grep -q "^[0-9][0-9]*$"; then
        TIMEOUT=$1
        shift
    fi
else
    # Formato HOST PORT [TIMEOUT]
    HOST=$1
    PORT=$2
    shift 2
    TIMEOUT=60
    
    if [ $# -gt 0 ] && echo "$1" | grep -q "^[0-9][0-9]*$"; then
        TIMEOUT=$1
        shift
    fi
fi

# Verificar se temos o separador --
if [ "$1" = "--" ]; then
    shift
fi

# Aguardar o serviço
if wait_for_service "$HOST" "$PORT" "$TIMEOUT"; then
    if [ $# -gt 0 ]; then
        log "Executando comando: $*"
        exec "$@"
    else
        log "Serviço disponível - nenhum comando para executar"
        exit 0
    fi
else
    log "Falha ao aguardar $HOST:$PORT"
    exit 1
fi