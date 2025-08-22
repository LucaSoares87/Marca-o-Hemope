# apply_fixes.py
import re
import os

def update_docker_compose_yml(file_path):
    print(f"Lendo {file_path}...")
    with open(file_path, 'r') as f:
        content = f.read()

    # 1. Alterar SA_PASSWORD para usar a variável de ambiente
    # Busca por SA_PASSWORD: "qualquercoisa" e substitui por MSSQL_SA_PASSWORD: ${SQLSERVER_PASSWORD}
    # Note: MSSQL_SA_PASSWORD é o nome correto da variável para a imagem do SQL Server
    content_updated = re.sub(r'SA_PASSWORD:\s*".*?"', r'MSSQL_SA_PASSWORD: ${SQLSERVER_PASSWORD}', content)

    # 2. Alterar a senha no healthcheck para usar a variável de ambiente
    # Procura pela linha do healthcheck que contém "-P", "senha_literal"
    # E substitui a senha literal pela variável de ambiente.
    # Esta regex é um pouco mais complexa para pegar a estrutura exata do test array
    healthcheck_regex = r'(healthcheck:\s*\n\s*test:\s*\[[^\]]*"-P",\s*)"[^"]+"([^\]]*\])'
    content_updated = re.sub(healthcheck_regex, r'\1"${SQLSERVER_PASSWORD}"\2', content_updated, flags=re.DOTALL)

    # 3. Aumentar start_period para 90s (se não for já 90s ou mais)
    # Procura por start_period: X duration e ajusta para 90s
    start_period_regex = r'(start_period:\s*)(\d+s)'
    match = re.search(start_period_regex, content_updated)
    if match:
        current_period = int(match.group(2)[:-1]) # Remove 's' e converte para int
        if current_period < 90:
            content_updated = re.sub(start_period_regex, r'\190s', content_updated)
            print(f"  - 'start_period' no docker-compose.yml atualizado para 90s.")
        else:
            print(f"  - 'start_period' no docker-compose.yml já é {current_period}s ou mais. Nenhuma alteração.")
    else:
        # Se start_period não for encontrado, adiciona. Isso pode ser mais complexo para ser preciso.
        # Por simplicidade, assumimos que ele já existe e só precisa ser ajustado.
        # Se não existir, a adição manual ou uma regex mais sofisticada seria necessária.
        print(f"  - Aviso: 'start_period' não encontrado ou não corresponde ao padrão esperado. Verifique manualmente.")


    if content != content_updated:
        with open(file_path, 'w') as f:
            f.write(content_updated)
        print(f"✅ {file_path} atualizado com sucesso!")
    else:
        print(f"☑️ {file_path} já está correto ou nenhuma alteração necessária.")


def update_env_file(file_path, new_password):
    print(f"Lendo {file_path}...")
    with open(file_path, 'r') as f:
        content = f.read()

    # 1. Atualizar SQLSERVER_PASSWORD
    # Verifica se a senha atual é diferente da nova senha
    password_line_regex = r'^(SQLSERVER_PASSWORD=).*$'
    current_password_match = re.search(password_line_regex, content, re.MULTILINE)

    content_updated = re.sub(password_line_regex, rf'SQLSERVER_PASSWORD={new_password}', content, flags=re.MULTILINE)

    # 2. Atualizar DATABASE_URL se estiver descomentada
    # Esta regex procura por DATABASE_URL="mssql+pyodbc://sa:SENHA_AQUI
    # e substitui a senha.
    database_url_regex = r'(^DATABASE_URL="mssql\+pyodbc:\/\/sa:)([^@]+)(@.*$)'
    content_updated = re.sub(database_url_regex, rf'\1{new_password}\3', content_updated, flags=re.MULTILINE)

    if content != content_updated:
        with open(file_path, 'w') as f:
            f.write(content_updated)
        print(f"✅ {file_path} atualizado com sucesso!")
    else:
        print(f"☑️ {file_path} já está correto ou nenhuma alteração necessária.")

if __name__ == "__main__":
    docker_compose_path = 'docker-compose.yml'
    env_path = '.env'

    # Defina a senha forte e única que você deseja usar.
    # Esta senha DEVE ser a mesma em .env e usada pelo SQL Server!
    DESIRED_SQL_PASSWORD = "Sp@rt1987!" # <<<<< ATENÇÃO: MUDE ESTA SENHA PARA ALGO ÚNICO E FORTE!

    if not os.path.exists(docker_compose_path):
        print(f"Erro: Arquivo '{docker_compose_path}' não encontrado. Certifique-se de que o script está no diretório raiz do seu projeto.")
    if not os.path.exists(env_path):
        print(f"Erro: Arquivo '{env_path}' não encontrado. Certifique-se de que o script está no diretório raiz do seu projeto.")

    if os.path.exists(docker_compose_path) and os.path.exists(env_path):
        update_docker_compose_yml(docker_compose_path)
        update_env_file(env_path, DESIRED_SQL_PASSWORD)
        print("\nRecomendações finais:")
        print("1. Salve todas as alterações nos arquivos.")
        print("2. Execute `docker-compose down -v` para remover o volume de dados do SQL Server (isso forçará uma nova inicialização com a senha correta).")
        print("3. Execute `docker-compose up --build` para subir os serviços novamente.")
        print("4. Verifique os logs cuidadosamente para garantir que a conexão foi estabelecida com sucesso.")