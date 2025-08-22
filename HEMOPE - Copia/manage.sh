#!/bin/bash
# manage.sh - Script de gerenciamento robusto para ambiente HEMOPE

set -euo pipefail

# Configurações
readonly SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
readonly PROJECT_NAME="hemope"
readonly COMPOSE_FILE="docker-compose.yml"

# Cores
readonly RED='\033[0;31m'
readonly GREEN='\033[0;32m'
readonly YELLOW='\033[1;33m'
readonly BLUE='\033[0;34m'
readonly NC='\033[0m'

# Função de logging
log() {
    local level="$1"
    shift
    local message="$*"
    local timestamp=$(date '+%Y-%m-%d %H:%M:%S')
    
    case "$level" in
        "INFO")    echo -e "${BLUE}[INFO]${NC}    [$timestamp] $message" ;;
        "WARN")    echo -e "${YELLOW}[WARN]${NC}    [$timestamp] $message" ;;
        "ERROR")   echo -e "${RED}[ERROR]${NC}   [$timestamp] $message" ;;
        "SUCCESS") echo -e "${GREEN}[SUCCESS]${NC} [$timestamp] $message" ;;
    esac
}

# Função para verificar pré-requisitos
check_prerequisites() {
    log "INFO" "Verificando pré-requisitos..."
    
    # Verificar Docker
    if ! command -v docker &> /dev/null; then
        log "ERROR" "Docker não está instalado"
        exit 1
    fi
    
    # Verificar Docker Compose
    if ! command -v docker-compose &> /dev/null && ! docker compose version &> /dev/null; then
        log "ERROR" "Docker Compose não está instalado"
        exit 1
    fi
    
    # Verificar arquivo .env
    if [ ! -f "$SCRIPT_DIR/.env" ]; then
        log "ERROR" "Arquivo .env não encontrado"
        exit 1
    fi
    
    # Verificar Dockerfile.sqlserver
    if [ ! -f "$SCRIPT_DIR/Dockerfile.sqlserver" ]; then
        log "ERROR" "Dockerfile.sqlserver não encontrado"
        exit 1
    fi
    
    # Verificar script de inicialização
    if [ ! -f "$SCRIPT_DIR/init-sqlserver-robust.sh" ]; then
        log "ERROR" "Script init-sqlserver-robust.sh não encontrado"
        exit 1
    fi
    
    log "SUCCESS" "Todos os pré-requisitos estão satisfeitos"
}

# Função para criar estrutura de diretórios
create_directories() {
    log "INFO" "Criando estrutura de diretórios..."
    
    local dirs=(
        "data/sqlserver/data"
        "data/sqlserver/logs"
        "data/sqlserver/backup"
        "scripts/sql"
        "scripts/monitor"
        "logs"
    )
    
    for dir in "${dirs[@]}"; do
        mkdir -p "$SCRIPT_DIR/$dir"
        log "INFO" "Diretório criado: $dir"
    done
    
    # Definir permissões
    chmod -R 755 "$SCRIPT_DIR/data"
    
    log "SUCCESS" "Estrutura de diretórios criada"
}

# Função para build
build_images() {
    log "INFO" "Construindo imagens Docker..."
    
    # Build sem cache para garantir versão mais recente
    if docker-compose build --no-cache --parallel; then
        log "SUCCESS" "Imagens construídas com sucesso"
    else
        log "ERROR" "Falha ao construir imagens"
        exit 1
    fi
}

# Função para iniciar serviços
start_services() {
    log "INFO" "Iniciando serviços..."
    
    # Criar diretórios se não existirem
    create_directories
    
    # Iniciar apenas serviços principais primeiro
    if docker-compose up -d sqlserver; then
        log "SUCCESS" "SQL Server iniciado"
    else
        log "ERROR" "Falha ao iniciar SQL Server"
        exit 1
    fi
    
    # Aguardar SQL Server estar saudável
    log "INFO" "Aguardando SQL Server ficar saudável..."
    local max_wait=300
    local waited=0
    
    while [ $waited -lt $max_wait ]; do
        if docker-compose ps sqlserver | grep -q "healthy"; then
            log "SUCCESS" "SQL Server está saudável"
            break
        fi
        
        log "INFO" "Aguardando... ($waited/${max_wait}s)"
        sleep 10
        waited=$((waited + 10))
    done
    
    if [ $waited -ge $max_wait ]; then
        log "ERROR" "Timeout: SQL Server não ficou saudável"
        docker-compose logs sqlserver
        exit 1
    fi
    
    # Iniciar API
    log "INFO" "Iniciando API..."
    if docker-compose up -d api; then
        log "SUCCESS" "API iniciada"
    else
        log "ERROR" "Falha ao iniciar API"
        exit 1
    fi
    
    log "SUCCESS" "Todos os serviços foram iniciados"
}

# Função para parar serviços
stop_services() {
    log "INFO" "Parando serviços..."
    
    if docker-compose down; then
        log "SUCCESS" "Serviços parados"
    else
        log "ERROR" "Falha ao parar serviços"
        exit 1
    fi
}

# Função para restart
restart_services() {
    log "INFO" "Reiniciando serviços..."
    stop_services
    start_services
}

# Função para limpar ambiente
clean_environment() {
    log "WARN" "ATENÇÃO: Esta operação irá remover todos os dados!"
    read -p "Tem certeza? (y/N): " -n 1 -r
    echo
    
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        log "INFO" "Limpando ambiente..."
        
        docker-compose down -v --remove-orphans
        docker system prune -af
        
        # Remover dados locais
        sudo rm -rf "$SCRIPT_DIR/data"
        
        log "SUCCESS" "Ambiente limpo"
    else
        log "INFO" "Operação cancelada"
    fi
}

# Função para mostrar logs
show_logs() {
    local service="${1:-}"
    
    if [ -n "$service" ]; then
        log "INFO" "Mostrando logs do serviço: $service"
        docker-compose logs -f "$service"
    else
        log "INFO" "Mostrando logs de todos os serviços"
        docker-compose logs -f
    fi
}

# Função para mostrar status
show_status() {
    log "INFO" "Status dos serviços:"
    docker-compose ps
    
    echo
    log "INFO" "Uso de recursos:"
    docker stats --no-stream --format "table {{.Container}}\t{{.CPUPerc}}\t{{.MemUsage}}\t{{.NetIO}}\t{{.BlockIO}}"
}

# Função para executar testes de conectividade
test_connectivity() {
    log "INFO" "Testando conectividade..."
    
    # Testar SQL Server
    if docker-compose exec sqlserver /opt/mssql-tools/bin/sqlcmd -S localhost -U sa -P "$SQLSERVER_PASSWORD" -Q "SELECT 1"; then
        log "SUCCESS" "Conectividade SQL Server: OK"
    else
        log "ERROR" "Conectividade SQL Server: FALHA"
    fi
    
    # Testar API
    if curl -f http://localhost:8000/health > /dev/null 2>&1; then
        log "SUCCESS" "Conectividade API: OK"
    else
        log "ERROR" "Conectividade API: FALHA"
    fi
}

# Função para backup
backup_data() {
    local backup_name="backup_$(date +%Y%m%d_%H%M%S)"
    local backup_dir="$SCRIPT_DIR/backups/$backup_name"
    
    log "INFO" "Criando backup: $backup_name"
    
    mkdir -p "$backup_dir"
    
    # Backup dos dados do SQL Server
    docker-compose exec sqlserver /opt/mssql-tools/bin/sqlcmd -S localhost -U sa -P "$SQLSERVER_PASSWORD" \
        -Q "BACKUP DATABASE [sistema_doacao] TO DISK = '/var/opt/mssql/backup/${backup_name}.bak'"
    
    # Copiar backup para host
    cp -r "$SCRIPT_DIR/data/sqlserver/backup/${backup_name}.bak" "$backup_dir/"
    
    log "SUCCESS" "Backup criado em: $backup_dir"
}

# Função de ajuda
show_help() {
    cat << EOF
Uso: $0 [COMANDO]

Comandos disponíveis:
  init          - Verificar pré-requisitos e criar estrutura
  build         - Construir imagens Docker
  start         - Iniciar todos os serviços
  stop          - Parar todos os serviços
  restart       - Reiniciar todos os serviços
  clean         - Limpar ambiente (REMOVE TODOS OS DADOS)
  logs [SERVIÇO] - Mostrar logs (opcionalmente de um serviço específico)
  status        - Mostrar status dos serviços
  test          - Testar conectividade
  backup        - Criar backup dos dados
  help          - Mostrar esta ajuda

Exemplos:
  $0 init       # Inicializar ambiente
  $0 start      # Iniciar serviços
  $0 logs api   # Ver logs da API
  $0 status     # Ver status
EOF
}

# Função principal
main() {
    local command="${1:-help}"
    
    case "$command" in
        "init")
            check_prerequisites
            create_directories
            ;;
        "build")
            check_prerequisites
            build_images
            ;;
        "start")
            check_prerequisites
            start_services
            ;;
        "stop")
            stop_services
            ;;
        "restart")
            restart_services
            ;;
        "clean")
            clean_environment
            ;;
        "logs")
            show_logs "${2:-}"
            ;;
        "status")
            show_status
            ;;
        "test")
            test_connectivity
            ;;
        "backup")
            backup_data
            ;;
        "help"|*)
            show_help
            ;;
    esac
}

# Executar função principal
main "$@"