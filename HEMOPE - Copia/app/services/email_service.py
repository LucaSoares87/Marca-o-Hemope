import smtplib
from email.mime.text import MIMEText
import logging
from app.core.config import settings  # Importa a instância de Settings
from app.schemas.schemas import Resultado  # Importe Resultado para tipagem

logger = logging.getLogger(__name__)


def enviar_email(destinatario: str, assunto: str, corpo: str):
    try:
        msg = MIMEText(corpo)
        msg['Subject'] = assunto
        msg['From'] = settings.EMAIL_USER
        msg['To'] = destinatario

        with smtplib.SMTP_SSL(settings.SMTP_SERVER, settings.SMTP_PORT) as server:
            server.login(settings.EMAIL_USER, settings.EMAIL_PASSWORD)
            server.sendmail(settings.EMAIL_USER, destinatario, msg.as_string())
        logger.info(f"Email enviado com sucesso para {destinatario}.")
    except Exception as e:
        logger.error(f"Erro ao enviar email para {destinatario}: {e}")
        raise  # Re-lança a exceção para que o chamador possa lidar com ela


def gerar_corpo_email(resultado: Resultado) -> str:
    """
    Gera o corpo do e-mail com base nos resultados.
    """
    logger.info(f"Gerando corpo de e-mail para resultado ID: {resultado.id}")
    # Certifique-se de que todos os campos usados aqui existam no modelo Resultado
    return (
        f"Olá,\n\n"
        f"Aqui estão seus resultados pós-doação:\n\n"
        f"Data da Coleta: {resultado.data_coleta.strftime('%d/%m/%Y')}\n"
        f"Hemoglobina: {resultado.hemoglobina or 'N/A'}\n"
        f"Hematócrito: {resultado.hematocrito or 'N/A'}\n"
        f"Leucócitos: {resultado.leucocitos or 'N/A'}\n"
        f"Plaquetas: {resultado.plaquetas or 'N/A'}\n"
        f"HIV: {resultado.hiv or 'N/A'}\n"
        f"Hepatite B: {resultado.hepatite_b or 'N/A'}\n"
        f"Hepatite C: {resultado.hepatite_c or 'N/A'}\n"
        f"Sífilis: {resultado.sifilis or 'N/A'}\n"
        f"Chagas: {resultado.chagas or 'N/A'}\n"
        f"HTLV: {resultado.htlv or 'N/A'}\n"
        f"Status: {resultado.status or 'N/A'}\n"
        f"Observações: {resultado.observacoes or 'N/A'}\n\n"
        f"Atenciosamente,\n"
        f"HEMOPE"
    )
