# app/routers/resultados.py
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from app.core.database import get_db
from app.models import models
from app.schemas import schemas
from app.services import email_service, sync_service  # Assumindo que existem e estão corretos
import logging

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post(
    "/",
    response_model=schemas.Resultado,
    status_code=status.HTTP_201_CREATED,
    tags=["Resultados"]
)
def create_resultado(resultado: schemas.ResultadoCreate, db: Session = Depends(get_db)):
    """
    Cria um novo resultado de exame para um doador.
    """
    doador = db.query(models.Doador).filter(models.Doador.id == resultado.doador_id).first()
    if not doador:
        logger.warning(f"Tentativa de criar resultado para doador_id {resultado.doador_id} que não existe.")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Doador não encontrado para associar o resultado."
        )

    try:
        novo_resultado = models.Resultado(**resultado.model_dump())
        db.add(novo_resultado)
        db.commit()
        db.refresh(novo_resultado)
        logger.info(f"Resultado criado para doador_id {novo_resultado.doador_id} com ID {novo_resultado.id}.")
        return novo_resultado
    except IntegrityError as e:
        db.rollback()
        logger.error(f"Erro de integridade ao criar resultado: {e}")
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Erro de integridade ao criar o resultado. Verifique os dados."
        )
    except Exception as e:
        db.rollback()
        logger.error(f"Erro inesperado ao criar resultado: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Ocorreu um erro interno ao criar o resultado."
        )


@router.get(
    "/{resultado_id}",
    response_model=schemas.Resultado,
    tags=["Resultados"]
)
def get_resultado(resultado_id: int, db: Session = Depends(get_db)):
    """
    Obtém um resultado de exame pelo ID.
    """
    resultado = db.query(models.Resultado).filter(models.Resultado.id == resultado_id).first()
    if not resultado:
        logger.warning(f"Tentativa de obter resultado com ID {resultado_id} que não existe.")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Resultado não encontrado."
        )
    return resultado


@router.put(
    "/{resultado_id}",
    response_model=schemas.Resultado,
    tags=["Resultados"]
)
def update_resultado(
        resultado_id: int,
        resultado_update: schemas.ResultadoUpdate,  # Usa o schema de atualização
        db: Session = Depends(get_db)
):
    """
    Atualiza um resultado de exame existente.
    """
    db_resultado = db.query(models.Resultado).filter(models.Resultado.id == resultado_id).first()
    if not db_resultado:
        logger.warning(f"Tentativa de atualizar resultado com ID {resultado_id} que não existe.")
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resultado não encontrado.")

    # Atualiza apenas os campos fornecidos na requisição
    for key, value in resultado_update.model_dump(exclude_unset=True).items():
        setattr(db_resultado, key, value)

    try:
        db.add(db_resultado)
        db.commit()
        db.refresh(db_resultado)
        logger.info(f"Resultado com ID {resultado_id} atualizado com sucesso.")
        return db_resultado
    except Exception as e:
        db.rollback()
        logger.error(f"Erro ao atualizar resultado com ID {resultado_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Ocorreu um erro interno ao atualizar o resultado: {e}"
        )


@router.delete(
    "/{resultado_id}",
    status_code=status.HTTP_204_NO_CONTENT
)
def delete_resultado(resultado_id: int, db: Session = Depends(get_db)):
    """
    Exclui um resultado de exame pelo ID.
    """
    db_resultado = db.query(models.Resultado).filter(models.Resultado.id == resultado_id).first()
    if db_resultado is None:
        logger.warning(f"Tentativa de excluir resultado com ID {resultado_id} que não existe.")
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resultado não encontrado")

    try:
        db.delete(db_resultado)
        db.commit()
        logger.info(f"Resultado com ID {resultado_id} excluído com sucesso.")
        return  # 204 No Content não retorna corpo
    except Exception as e:
        db.rollback()
        logger.error(f"Erro ao excluir resultado com ID {resultado_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Ocorreu um erro interno ao excluir o resultado: {e}"
        )


@router.post("/sincronizar", tags=["Resultados"])
def sincronizar_resultados(db: Session = Depends(get_db)):
    """
    Sincroniza resultados de exames com um sistema externo.
    (Requer implementação detalhada em app.services.sync_service)
    """
    try:
        # Exemplo: busca todos os resultados pendentes ou não sincronizados
        resultados_para_sincronizar = db.query(models.Resultado).filter(models.Resultado.status == "PENDENTE").all()
        # Ou uma lógica mais complexa para identificar o que precisa ser sincronizado

        if not resultados_para_sincronizar:
            return {"mensagem": "Nenhum resultado para sincronizar."}

        sync_service.sincronizar_resultados(resultados_para_sincronizar)
        # Atualizar status após sincronização (exemplo)
        for res in resultados_para_sincronizar:
            res.status = "SINCRONIZADO"  # Ou outro status apropriado
            db.add(res)
        db.commit()

        logger.info(f"{len(resultados_para_sincronizar)} resultados sincronizados com sucesso.")
        return {"mensagem": f"{len(resultados_para_sincronizar)} resultados sincronizados com sucesso."}
    except Exception as e:
        db.rollback()
        logger.error(f"Erro ao sincronizar resultados: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Erro ao sincronizar resultados: {e}"
        )


@router.post("/enviar_resultados/{doador_id}", tags=["Resultados"])
def enviar_resultados(doador_id: int, db: Session = Depends(get_db)):
    """
    Envia os resultados de exames de um doador por e-mail.
    (Requer implementação detalhada em app.services.email_service)
    """
    doador = db.query(models.Doador).filter(models.Doador.id == doador_id).first()

    # CORREÇÃO CRÍTICA: Obter o resultado mais recente se houver múltiplos
    resultado = db.query(models.Resultado) \
        .filter(models.Resultado.doador_id == doador_id) \
        .order_by(models.Resultado.data_resultado.desc()) \
        .first()

    if not doador or not resultado:
        logger.warning(f"Tentativa de enviar email para doador ID {doador_id}: doador ou resultado não encontrado.")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Doador ou resultado não encontrado para envio de e-mail."
        )

    try:
        corpo = email_service.gerar_corpo_email(resultado)
        email_service.enviar_email(doador.email, "Seus resultados pós-doação", corpo)
        logger.info(f"Email com resultados enviado com sucesso para {doador.email}.")
        return {"mensagem": "Email enviado com sucesso"}
    except Exception as e:
        logger.error(f"Erro ao enviar email com resultados para {doador.email}: {e}")
        # Em produção, você pode querer apenas logar e não retornar 500 para o cliente
        # se o erro de email não for crítico para a operação da API.
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Erro ao enviar e-mail: {e}"
        )