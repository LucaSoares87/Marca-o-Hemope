# app/routers/doadores.py
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError # Para tratar erros de integridade (ex: email/cpf duplicado)
from app.core.database import get_db # Importa a função de dependência do DB
from app.models import models
from app.schemas import schemas # Certifique-se de que seus schemas estão corretos aqui
import logging

logger = logging.getLogger(__name__)

router = APIRouter()

# Removendo a função get_db() duplicada daqui, pois já está em app.core.database

@router.post(
    "/", # Alterado de "/cadastrar" para ser "/" se o prefixo for "/doadores" em main.py
    response_model=schemas.Doador, # Assumindo que você tem um schema Doador para a resposta
    status_code=status.HTTP_201_CREATED # Retorna 201 Created para sucesso
)
def create_doador(doador: schemas.DoadorCreate, db: Session = Depends(get_db)):
    """
    Cria um novo doador no banco de dados.
    """
    try:
        # Usar **doador.dict() para desempacotar os dados do Pydantic para o modelo SQLAlchemy
        novo_doador = models.Doador(**doador.model_dump()) # Use .model_dump() para Pydantic v2
        db.add(novo_doador)
        db.commit()
        db.refresh(novo_doador)
        logger.info(f"Doador '{novo_doador.nome}' cadastrado com sucesso. ID: {novo_doador.id}")
        return novo_doador # Retorna o objeto doador completo, que será validado pelo response_model
    except IntegrityError as e:
        db.rollback()
        # Tratar erros de duplicidade (e-mail, CPF, etc.)
        if "cpf" in str(e).lower():
            detail = "CPF já cadastrado."
        elif "email" in str(e).lower():
            detail = "Email já cadastrado."
        else:
            detail = "Erro de integridade ao cadastrar doador."
        logger.error(f"Erro de integridade ao criar doador: {e}")
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, # 409 Conflict para recurso duplicado
            detail=detail
        )
    except Exception as e:
        db.rollback()
        logger.error(f"Erro inesperado ao criar doador: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Ocorreu um erro interno ao cadastrar o doador: {e}"
        )

# Exemplo de GET (Listar todos os doadores)
@router.get(
    "/",
    response_model=list[schemas.Doador], # Retorna uma lista de objetos Doador
    status_code=status.HTTP_200_OK
)
def read_all_doadores(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    """
    Lista todos os doadores com paginação.
    """
    doadores = db.query(models.Doador).offset(skip).limit(limit).all()
    logger.info(f"Listando {len(doadores)} doadores (skip={skip}, limit={limit}).")
    return doadores

# Exemplo de GET (Obter Doador por ID)
@router.get(
    "/{doador_id}",
    response_model=schemas.Doador,
    status_code=status.HTTP_200_OK
)
def read_doador(doador_id: int, db: Session = Depends(get_db)):
    """
    Obtém os detalhes de um doador específico pelo ID.
    """
    doador = db.query(models.Doador).filter(models.Doador.id == doador_id).first()
    if doador is None:
        logger.warning(f"Doador com ID {doador_id} não encontrado.")
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Doador não encontrado")
    logger.info(f"Doador com ID {doador_id} encontrado: {doador.nome}.")
    return doador

# Exemplo de PUT (Atualizar Doador)
@router.put(
    "/{doador_id}",
    response_model=schemas.Doador, # Retorna o objeto Doador atualizado
    status_code=status.HTTP_200_OK
)
def update_doador(doador_id: int, doador: schemas.DoadorCreate, db: Session = Depends(get_db)):
    """
    Atualiza um doador existente pelo ID.
    """
    db_doador = db.query(models.Doador).filter(models.Doador.id == doador_id).first()
    if db_doador is None:
        logger.warning(f"Tentativa de atualizar doador com ID {doador_id} que não existe.")
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Doador não encontrado")

    try:
        # Atualiza os atributos do objeto doador existente
        for key, value in doador.model_dump(exclude_unset=True).items(): # Use .model_dump(exclude_unset=True) para Pydantic v2
            setattr(db_doador, key, value)

        db.commit()
        db.refresh(db_doador)
        logger.info(f"Doador com ID {doador_id} atualizado com sucesso.")
        return db_doador
    except IntegrityError as e:
        db.rollback()
        # Tratar erros de duplicidade (e-mail, CPF, etc.)
        if "cpf" in str(e).lower():
            detail = "CPF já cadastrado para outro doador."
        elif "email" in str(e).lower():
            detail = "Email já cadastrado para outro doador."
        else:
            detail = "Erro de integridade ao atualizar doador."
        logger.error(f"Erro de integridade ao atualizar doador com ID {doador_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=detail
        )
    except Exception as e:
        db.rollback()
        logger.error(f"Erro ao atualizar doador com ID {doador_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Ocorreu um erro interno ao atualizar o doador: {e}"
        )

# Exemplo de DELETE (Excluir Doador)
@router.delete(
    "/{doador_id}",
    status_code=status.HTTP_204_NO_CONTENT # Retorna 204 No Content para exclusão bem-sucedida
)
def delete_doador(doador_id: int, db: Session = Depends(get_db)):
    """
    Exclui um doador pelo ID.
    """
    db_doador = db.query(models.Doador).filter(models.Doador.id == doador_id).first()
    if db_doador is None:
        logger.warning(f"Tentativa de excluir doador com ID {doador_id} que não existe.")
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Doador não encontrado")

    try:
        db.delete(db_doador)
        db.commit()
        logger.info(f"Doador com ID {doador_id} excluído com sucesso.")
        # Fastapi lida com 204 No Content automaticamente, não precisa retornar JSON.
        return # Retorna None para 204 No Content
    except Exception as e:
        db.rollback()
        logger.error(f"Erro ao excluir doador com ID {doador_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Ocorreu um erro interno ao excluir o doador: {e}"
        )