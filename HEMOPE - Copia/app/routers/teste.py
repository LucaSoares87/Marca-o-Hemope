from fastapi.testclient import TestClient
from app.main import app
from datetime import date, datetime
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.core.database import Base, get_db, DATABASE_URL
from app.models import models
from unittest.mock import patch  # Importar patch para mockar serviços

client = TestClient(app)

# A URL de teste já está pegando de DATABASE_URL, que pega do .env
TEST_DATABASE_URL = DATABASE_URL

engine = create_engine(TEST_DATABASE_URL)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture(scope="module")
def setup_database():
    """Cria e remove tabelas do banco de dados de teste para o módulo de testes."""
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture(scope="function")
def db_session(setup_database):
    """
    Fornece uma sessão de banco de dados para cada teste,
    garantindo que os dados sejam revertidos após cada teste.
    """
    connection = engine.connect()
    transaction = connection.begin()
    session = TestingSessionLocal(bind=connection)
    # Sobrescreve a dependência get_db para usar a sessão de teste
    app.dependency_overrides[get_db] = lambda: session
    yield session
    session.close()
    transaction.rollback()  # Garante que os dados sejam revertidos após o teste
    connection.close()
    # Limpa a sobrescrita da dependência para não afetar outros testes
    app.dependency_overrides = {}


# --- Testes de Rotas Genéricas ---

def test_docs_endpoint():
    response = client.get("/docs")
    assert response.status_code == 200
    assert b"Swagger UI" in response.content


def test_root_endpoint():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json()["status"] == "online"


def test_health_check():
    response = client.get("/health")
    assert response.status_code == 200
    json = response.json()
    assert json["status"] == "healthy"
    assert json["database"] == "connected"


# --- Testes para Doadores ---

def test_create_doador(db_session):
    """Testa a criação de um novo doador via POST."""
    doador_data = {
        "nome": "João Teste",
        "cpf": "123.456.789-00",
        "email": "joao.teste@example.com",
        "telefone": "999998888",
        "data_nascimento": str(date(1990, 5, 10)),
        "endereco": "Rua dos Testes, 456",
        "tipo_sanguineo": "O+",
    }
    response = client.post("/doadores/", json=doador_data)

    assert response.status_code == 201
    response_json = response.json()
    assert "id" in response_json
    assert response_json["nome"] == "João Teste"
    assert response_json["email"] == "joao.teste@example.com"
    assert response_json["cpf"] == "123.456.789-00"


def test_create_doador_duplicate_cpf(db_session):
    """Testa a criação de doador com CPF duplicado."""
    doador_data_1 = {
        "nome": "Doador Um", "cpf": "111.111.111-11", "email": "um@example.com",
        "telefone": "111111111", "data_nascimento": str(date(1980, 1, 1)),
        "tipo_sanguineo": "A+"
    }
    client.post("/doadores/", json=doador_data_1)

    doador_data_2 = {
        "nome": "Doador Dois", "cpf": "111.111.111-11", "email": "dois@example.com",
        "telefone": "222222222", "data_nascimento": str(date(1990, 2, 2)),
        "tipo_sanguineo": "B-"
    }
    response = client.post("/doadores/", json=doador_data_2)
    assert response.status_code == 409
    assert "CPF já cadastrado." in response.json()["detail"]


def test_get_doador(db_session):
    """Testa a obtenção de um doador existente."""
    doador_data = {
        "nome": "Doador Get", "cpf": "222.333.444-55", "email": "get@example.com",
        "telefone": "333334444", "data_nascimento": str(date(1975, 6, 15)),
        "tipo_sanguineo": "O-"
    }
    create_response = client.post("/doadores/", json=doador_data)
    doador_id = create_response.json()["id"]

    get_response = client.get(f"/doadores/{doador_id}")
    assert get_response.status_code == 200
    assert get_response.json()["nome"] == "Doador Get"
    assert get_response.json()["id"] == doador_id


def test_get_doador_not_found(db_session):
    """Testa a obtenção de um doador inexistente."""
    response = client.get("/doadores/9999")
    assert response.status_code == 404
    assert response.json()["detail"] == "Doador não encontrado"


def test_update_doador(db_session):
    """Testa a atualização de um doador."""
    doador_data = {
        "nome": "Doador Original", "cpf": "999.888.777-66", "email": "original@example.com",
        "telefone": "111111111", "data_nascimento": str(date(1980, 1, 1)),
        "tipo_sanguineo": "A+"
    }
    create_response = client.post("/doadores/", json=doador_data)
    doador_id = create_response.json()["id"]

    update_data = {"email": "novo.email@example.com", "telefone": "987654321"}
    response = client.put(f"/doadores/{doador_id}", json=update_data)
    assert response.status_code == 200
    response_json = response.json()
    assert response_json["email"] == "novo.email@example.com"
    assert response_json["telefone"] == "987654321"
    assert response_json["nome"] == "Doador Original"  # Nome não mudou


def test_delete_doador(db_session):
    """Testa a exclusão de um doador."""
    doador_data = {
        "nome": "Doador para Deletar", "cpf": "101.202.303-40", "email": "delete@example.com",
        "telefone": "555555555", "data_nascimento": str(date(1995, 3, 3)),
        "tipo_sanguineo": "AB+"
    }
    create_response = client.post("/doadores/", json=doador_data)
    doador_id = create_response.json()["id"]

    delete_response = client.delete(f"/doadores/{doador_id}")
    assert delete_response.status_code == 204  # No Content

    get_response = client.get(f"/doadores/{doador_id}")
    assert get_response.status_code == 404  # Doador não deve ser encontrado


# --- Testes para Resultados ---

def test_create_resultado(db_session):
    """Testa a criação de um novo resultado."""
    doador_data = {
        "nome": "Doador Res Teste", "cpf": "111.222.333-44", "email": "resteste@example.com",
        "telefone": "111112222", "data_nascimento": str(date(1985, 1, 15)),
        "tipo_sanguineo": "A-"
    }
    response_doador = client.post("/doadores/", json=doador_data)
    doador_id = response_doador.json()["id"]

    resultado_data = {
        "doador_id": doador_id,
        "data_coleta": str(date(2025, 7, 20)),
        "hemoglobina": "14.0",
        "hiv": "NEGATIVO",
        "status": "APROVADO"
    }
    response = client.post("/resultados/", json=resultado_data)
    assert response.status_code == 201
    response_json = response.json()
    assert "id" in response_json
    assert response_json["doador_id"] == doador_id
    assert response_json["status"] == "APROVADO"


def test_create_resultado_doador_not_found(db_session):
    """Testa a criação de resultado para um doador inexistente."""
    resultado_data = {
        "doador_id": 9999,  # Doador inexistente
        "data_coleta": str(date(2025, 7, 20)),
        "hemoglobina": "14.0",
        "hiv": "NEGATIVO",
        "status": "APROVADO"
    }
    response = client.post("/resultados/", json=resultado_data)
    assert response.status_code == 404
    assert response.json()["detail"] == "Doador não encontrado para associar o resultado."


def test_get_resultado(db_session):
    """Testa a obtenção de um resultado existente."""
    doador_data = {
        "nome": "Doador Res Get", "cpf": "333.444.555-66", "email": "resget@example.com",
        "telefone": "333333333", "data_nascimento": str(date(1982, 2, 20)),
        "tipo_sanguineo": "B+"
    }
    response_doador = client.post("/doadores/", json=doador_data)
    doador_id = response_doador.json()["id"]

    resultado_data = {
        "doador_id": doador_id,
        "data_coleta": str(date(2025, 8, 1)),
        "hemoglobina": "13.5",
        "hiv": "NEGATIVO",
        "status": "APROVADO"
    }
    create_response = client.post("/resultados/", json=resultado_data)
    resultado_id = create_response.json()["id"]

    get_response = client.get(f"/resultados/{resultado_id}")
    assert get_response.status_code == 200
    assert get_response.json()["id"] == resultado_id
    assert get_response.json()["doador_id"] == doador_id
    assert get_response.json()["hemoglobina"] == "13.5"


def test_update_resultado(db_session):
    """Testa a atualização de um resultado."""
    doador_data = {
        "nome": "Doador Res Update", "cpf": "444.555.666-77", "email": "resupdate@example.com",
        "telefone": "444444444", "data_nascimento": str(date(1978, 4, 25)),
        "tipo_sanguineo": "AB-"
    }
    response_doador = client.post("/doadores/", json=doador_data)
    doador_id = response_doador.json()["id"]

    resultado_data = {
        "doador_id": doador_id,
        "data_coleta": str(date(2025, 9, 10)),
        "hemoglobina": "12.0",
        "hiv": "POSITIVO",  # Valor inicial
        "status": "PENDENTE"
    }
    create_response = client.post("/resultados/", json=resultado_data)
    resultado_id = create_response.json()["id"]

    update_data = {"hiv": "NEGATIVO", "status": "APROVADO", "hemoglobina": "14.5"}
    response = client.put(f"/resultados/{resultado_id}", json=update_data)
    assert response.status_code == 200
    response_json = response.json()
    assert response_json["hiv"] == "NEGATIVO"
    assert response_json["status"] == "APROVADO"
    assert response_json["hemoglobina"] == "14.5"


def test_delete_resultado(db_session):
    """Testa a exclusão de um resultado."""
    doador_data = {
        "nome": "Doador Res Delete", "cpf": "555.666.777-88", "email": "resdelete@example.com",
        "telefone": "555555555", "data_nascimento": str(date(1992, 6, 30)),
        "tipo_sanguineo": "O+"
    }
    response_doador = client.post("/doadores/", json=doador_data)
    doador_id = response_doador.json()["id"]

    resultado_data = {
        "doador_id": doador_id,
        "data_coleta": str(date(2025, 10, 5)),
        "hemoglobina": "16.0",
        "hiv": "NEGATIVO",
        "status": "PENDENTE"
    }
    create_response = client.post("/resultados/", json=resultado_data)
    resultado_id = create_response.json()["id"]

    delete_response = client.delete(f"/resultados/{resultado_id}")
    assert delete_response.status_code == 204

    get_response = client.get(f"/resultados/{resultado_id}")
    assert get_response.status_code == 404


def test_enviar_resultados_email_mocked(db_session, mocker):
    """Testa o envio de e-mail mockando os serviços de e-mail."""
    doador_data = {
        "nome": "Email Teste Doador", "cpf": "555.666.777-88", "email": "email.teste@example.com",
        "telefone": "555556666", "data_nascimento": str(date(1970, 10, 1)),
        "endereco": "Av. Teste, 789", "tipo_sanguineo": "B+"
    }
    response_doador = client.post("/doadores/", json=doador_data)
    doador_id = response_doador.json()["id"]

    # Criar múltiplos resultados para testar a busca do mais recente
    resultado_data_antigo = {
        "doador_id": doador_id, "data_coleta": str(date(2025, 7, 20)),
        "hemoglobina": "14.0", "hiv": "NEGATIVO", "status": "PENDENTE"
    }
    client.post("/resultados/", json=resultado_data_antigo)

    resultado_data_recente = {
        "doador_id": doador_id, "data_coleta": str(date(2025, 7, 25)),  # Data mais recente
        "hemoglobina": "15.0", "hiv": "NEGATIVO", "status": "APROVADO"
    }
    client.post("/resultados/", json=resultado_data_recente)

    # Mockar os serviços de email
    mock_gerar_corpo = mocker.patch("app.services.email_service.gerar_corpo_email")
    mock_enviar_email = mocker.patch("app.services.email_service.enviar_email")

    # Definir um retorno para a função mockada
    mock_gerar_corpo.return_value = "Corpo do email simulado para o resultado mais recente."

    response = client.post(f"/resultados/enviar_resultados/{doador_id}")
    assert response.status_code == 200
    assert response.json()["mensagem"] == "Email enviado com sucesso"

    # Verificar se as funções mockadas foram chamadas
    mock_gerar_corpo.assert_called_once()
    # Verificar se foi chamado com o resultado MAIS RECENTE
    assert mock_gerar_corpo.call_args[0][0].hemoglobina == "15.0"
    mock_enviar_email.assert_called_once_with(
        "email.teste@example.com",
        "Seus resultados pós-doação",
        "Corpo do email simulado para o resultado mais recente."
    )


def test_sincronizar_resultados_mocked(db_session, mocker):
    """Testa a sincronização de resultados mockando o serviço de sincronização."""
    # Mockar o serviço de sincronização
    mock_sincronizar = mocker.patch("app.services.sync_service.sincronizar_resultados")

    # Criar um doador e um resultado PENDENTE
    doador_data = {
        "nome": "Doador Sync", "cpf": "666.777.888-99", "email": "sync@example.com",
        "telefone": "666666666", "data_nascimento": str(date(1991, 7, 7)),
        "tipo_sanguineo": "A+"
    }
    response_doador = client.post("/doadores/", json=doador_data)
    doador_id = response_doador.json()["id"]

    resultado_data = {
        "doador_id": doador_id,
        "data_coleta": str(date(2025, 11, 1)),
        "hemoglobina": "14.8",
        "hiv": "NEGATIVO",
        "status": "PENDENTE"  # Este será sincronizado
    }
    client.post("/resultados/", json=resultado_data)

    response = client.post("/resultados/sincronizar")
    assert response.status_code == 200
    assert response.json()["mensagem"] == "1 resultados sincronizados com sucesso."

    # Verificar se a função mockada foi chamada
    mock_sincronizar.assert_called_once()
    # Você pode inspecionar os argumentos se precisar verificar os resultados enviados para sincronização
    assert len(mock_sincronizar.call_args[0][0]) == 1  # A lista de resultados
    assert mock_sincronizar.call_args[0][0][0].hemoglobina == "14.8"

    # Verificar se o status foi atualizado no banco (obtendo novamente o resultado)
    sincronizado_resultado = db_session.query(models.Resultado).first()
    assert sincronizado_resultado.status == "SINCRONIZADO"  # Assumindo que a rota altera o status