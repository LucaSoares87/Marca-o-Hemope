#!/bin/bash
# setup-environment.sh - Configuração inicial completa do ambiente HEMOPE

set -euo pipefail

# Configurações
readonly SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
readonly PROJECT_NAME="hemope"

# Cores para output
readonly RED='\033[0;31m'
readonly GREEN='\033[0;32m'
readonly YELLOW='\033[1;33m'
readonly BLUE='\033[0;34m'
readonly PURPLE='\033[0;35m'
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
        "HEADER")  echo -e "${PURPLE}[SETUP]${NC}   [$timestamp] $message" ;;
    esac
}

# Banner inicial
show_banner() {
    echo -e "${PURPLE}"
    cat << 'EOF'
╔══════════════════════════════════════════════════════════════╗
║                     HEMOPE SETUP SCRIPT                     ║
║              Sistema de Gerenciamento de Doações            ║
╚══════════════════════════════════════════════════════════════╝
EOF
    echo -e "${NC}"
}

# Verificar se está rodando no Windows (WSL/Git Bash)
check_windows_environment() {
    if [[ "$OSTYPE" == "msys" || "$OSTYPE" == "cygwin" || -n "${WSL_DISTRO_NAME:-}" ]]; then
        log "INFO" "Ambiente Windows detectado (WSL/Git Bash)"
        return 0
    fi
    return 1
}

# Função para verificar pré-requisitos
check_system_requirements() {
    log "HEADER" "Verificando pré-requisitos do sistema..."
    
    local requirements_met=true
    
    # Verificar Docker
    if command -v docker &> /dev/null; then
        local docker_version=$(docker --version | cut -d' ' -f3 | cut -d',' -f1)
        log "SUCCESS" "Docker encontrado: versão $docker_version"
        
        # Verificar se Docker está rodando
        if docker info &> /dev/null; then
            log "SUCCESS" "Docker daemon está rodando"
        else
            log "ERROR" "Docker daemon não está rodando. Inicie o Docker Desktop."
            requirements_met=false
        fi
    else
        log "ERROR" "Docker não está instalado"
        requirements_met=false
    fi
    
    # Verificar Docker Compose
    if command -v docker-compose &> /dev/null; then
        local compose_version=$(docker-compose --version | cut -d' ' -f3 | cut -d',' -f1)
        log "SUCCESS" "Docker Compose encontrado: versão $compose_version"
    elif docker compose version &> /dev/null 2>&1; then
        local compose_version=$(docker compose version --short)
        log "SUCCESS" "Docker Compose (plugin) encontrado: versão $compose_version"
    else
        log "ERROR" "Docker Compose não está instalado"
        requirements_met=false
    fi
    
    # Verificar disponibilidade de portas
    local ports=(1433 8000 6379)
    for port in "${ports[@]}"; do
        if check_windows_environment; then
            # No Windows, usar netstat
            if netstat -ano | grep ":$port " | grep LISTENING &> /dev/null; then
                log "WARN" "Porta $port já está em uso"
            else
                log "SUCCESS" "Porta $port está disponível"
            fi
        else
            # No Linux/macOS, usar ss ou netstat
            if command -v ss &> /dev/null; then
                if ss -tulpn | grep ":$port " &> /dev/null; then
                    log "WARN" "Porta $port já está em uso"
                else
                    log "SUCCESS" "Porta $port está disponível"
                fi
            elif netstat -tulpn 2>/dev/null | grep ":$port " &> /dev/null; then
                log "WARN" "Porta $port já está em uso"
            else
                log "SUCCESS" "Porta $port está disponível"
            fi
        fi
    done
    
    # Verificar espaço em disco
    local available_space
    if check_windows_environment; then
        # No Windows, verificar espaço disponível
        available_space=$(df -h . 2>/dev/null | tail -1 | awk '{print $4}' | sed 's/G//' | cut -d'.' -f1 || echo "0")
    else
        available_space=$(df -h . | tail -1 | awk '{print $4}' | sed 's/G//' | cut -d'.' -f1)
    fi
    
    if [ "${available_space:-0}" -gt 5 ]; then
        log "SUCCESS" "Espaço em disco suficiente: ${available_space}GB disponível"
    else
        log "WARN" "Pouco espaço em disco: ${available_space}GB disponível (recomendado: 5GB+)"
    fi
    
    if [ "$requirements_met" = false ]; then
        log "ERROR" "Alguns pré-requisitos não foram atendidos. Resolva os problemas acima antes de continuar."
        exit 1
    fi
    
    log "SUCCESS" "Todos os pré-requisitos foram atendidos"
}

# Criar estrutura de diretórios
create_directory_structure() {
    log "HEADER" "Criando estrutura de diretórios..."
    
    local directories=(
        "data/sqlserver/data"
        "data/sqlserver/logs" 
        "data/sqlserver/backup"
        "data/redis"
        "logs/api"
        "logs/sqlserver"
        "scripts/sql"
        "scripts/monitor"
        "scripts/backup"
        "backups"
        "uploads"
        "temp"
    )
    
    for dir in "${directories[@]}"; do
        if mkdir -p "$SCRIPT_DIR/$dir" 2>/dev/null; then
            log "SUCCESS" "Diretório criado: $dir"
        else
            log "WARN" "Não foi possível criar diretório: $dir (pode já existir)"
        fi
    done
    
    # Configurar permissões (se não for Windows)
    if ! check_windows_environment; then
        chmod -R 755 "$SCRIPT_DIR/data" 2>/dev/null || true
        chmod -R 755 "$SCRIPT_DIR/logs" 2>/dev/null || true
    fi
    
    log "SUCCESS" "Estrutura de diretórios criada"
}

# Validar arquivo .env
validate_env_file() {
    log "HEADER" "Validando arquivo .env..."
    
    if [ ! -f "$SCRIPT_DIR/.env" ]; then
        log "ERROR" "Arquivo .env não encontrado"
        log "INFO" "Criando arquivo .env de exemplo..."
        
        cat > "$SCRIPT_DIR/.env" << 'EOF'
# .env - Configurações do ambiente HEMOPE

# --- SQL Server ---
SQLSERVER_SERVER=sqlserver
SQLSERVER_PORT=1433
SQLSERVER_DATABASE=sistema_doacao
SQLSERVER_USERNAME=sa
SQLSERVER_PASSWORD=Hemope@2024!Strong
SQLSERVER_DRIVER=ODBC Driver 18 for SQL Server

# --- SMTP ---
SMTP_SERVER=smtp.gmail.com
SMTP_PORT=587
EMAIL_USER=seu_email@gmail.com
EMAIL_PASSWORD=sua_senha_app

# --- Redis ---
REDIS_HOST=redis
REDIS_PORT=6379
REDIS_DB=0

# --- FastAPI ---
PYTHONPATH=/app
DEBUG=true
SECRET_KEY=hemope-secret-key-change-in-production
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30

# --- Database URLs ---
DATABASE_URL=mssql+pyodbc://sa:Hemope@2024!Strong@sqlserver:1433/sistema_doacao?driver=ODBC+Driver+18+for+SQL+Server&TrustServerCertificate=yes&Encrypt=no
REDIS_URL=redis://redis:6379/0
EOF
        
        log "SUCCESS" "Arquivo .env criado. IMPORTANTE: Revise e configure as senhas!"
        log "WARN" "ALTERE a senha do SQL Server (SQLSERVER_PASSWORD) antes de prosseguir!"
    else
        log "SUCCESS" "Arquivo .env encontrado"
    fi
    
    # Verificar variáveis obrigatórias
    local required_vars=(
        "SQLSERVER_PASSWORD"
        "SQLSERVER_DATABASE"
        "SECRET_KEY"
    )
    
    source "$SCRIPT_DIR/.env"
    
    for var in "${required_vars[@]}"; do
        if [ -z "${!var:-}" ]; then
            log "ERROR" "Variável obrigatória não definida: $var"
            exit 1
        else
            log "SUCCESS" "Variável $var está definida"
        fi
    done
}

# Criar arquivo init-db.sql se não existir
create_init_db_script() {
    log "HEADER" "Verificando script de inicialização do banco..."
    
    if [ ! -f "$SCRIPT_DIR/init-db.sql" ]; then
        log "INFO" "Criando script básico de inicialização do banco..."
        
        cat > "$SCRIPT_DIR/init-db.sql" << 'EOF'
-- init-db.sql - Script de inicialização do banco HEMOPE
USE master;
GO

-- Criar banco se não existir
IF NOT EXISTS (SELECT name FROM sys.databases WHERE name = 'sistema_doacao')
BEGIN
    CREATE DATABASE sistema_doacao;
    PRINT 'Database sistema_doacao created successfully';
END
ELSE
BEGIN
    PRINT 'Database sistema_doacao already exists';
END
GO

USE sistema_doacao;
GO

-- Exemplo de tabela inicial (ajuste conforme necessário)
IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'usuarios')
BEGIN
    CREATE TABLE usuarios (
        id INT IDENTITY(1,1) PRIMARY KEY,
        nome NVARCHAR(255) NOT NULL,
        email NVARCHAR(255) UNIQUE NOT NULL,
        senha_hash NVARCHAR(255) NOT NULL,
        ativo BIT DEFAULT 1,
        criado_em DATETIME2 DEFAULT GETDATE(),
        atualizado_em DATETIME2 DEFAULT GETDATE()
    );
    PRINT 'Table usuarios created successfully';
END
ELSE
BEGIN
    PRINT 'Table usuarios already exists';
END
GO

PRINT 'Database initialization completed successfully';
EOF
        
        log "SUCCESS" "Script de inicialização do banco criado"
    else
        log "SUCCESS" "Script de inicialização do banco já existe"
    fi
}

# Verificar arquivos Docker
verify_docker_files() {
    log "HEADER" "Verificando arquivos Docker..."
    
    local docker_files=(
        "Dockerfile"
        "Dockerfile.sqlserver"
        "docker-compose.yml"
        "init-sqlserver-robust.sh"
    )
    
    for file in "${docker_files[@]}"; do
        if [ -f "$SCRIPT_DIR/$file" ]; then
            log "SUCCESS" "Arquivo encontrado: $file"
        else
            log "ERROR" "Arquivo não encontrado: $file"
            log "INFO" "Este arquivo deve ser criado conforme os artifacts fornecidos"
        fi
    done
}

# Tornar scripts executáveis
make_scripts_executable() {
    log "HEADER" "Configurando permissões dos scripts..."
    
    local scripts=(
        "init-sqlserver-robust.sh"
        "manage.sh"
        "setup-environment.sh"
    )
    
    for script in "${scripts[@]}"; do
        if [ -f "$SCRIPT_DIR/$script" ]; then
            chmod +x "$SCRIPT_DIR/$script" 2>/dev/null || true
            log "SUCCESS" "Script executável: $script"
        fi
    done
}

# Testar conectividade de rede
test_network_connectivity() {
    log "HEADER" "Testando conectividade de rede..."
    
    # Testar conectividade com repositórios Docker
    local test_urls=(
        "mcr.microsoft.com"
        "docker.io"
        "packages.microsoft.com"
    )
    
    for url in "${test_urls[@]}"; do
        if ping -c 1 -W 5 "$url" &> /dev/null || \
           curl -s --connect-timeout 5 "https://$url" &> /dev/null; then
            log "SUCCESS" "Conectividade OK: $url"
        else
            log "WARN" "Problemas de conectividade: $url"
        fi
    done
}

# Função principal de setup
main() {
    show_banner
    
    log "HEADER" "Iniciando configuração do ambiente HEMOPE..."
    
    # Executar todas as verificações e configurações
    check_system_requirements
    create_directory_structure
    validate_env_file
    create_init_db_script
    verify_docker_files
    make_scripts_executable
    test_network_connectivity
    
    log "SUCCESS" "=== CONFIGURAÇÃO CONCLUÍDA ==="
    echo
    log "INFO" "Próximos passos:"
    log "INFO" "1. Revise o arquivo .env e ajuste as configurações conforme necessário"
    log "INFO" "2. Execute: ./manage.sh init"
    log "INFO" "3. Execute: ./manage.sh build"
    log "INFO" "4. Execute: ./manage.sh start"
    log "INFO" "5. Acesse http://localhost:8000 para verificar a API"
    echo
    log "WARN" "IMPORTANTE: Altere as senhas padrão no arquivo .env antes de usar em produção!"
    echo
}

# Executar setup
main "$@"