# app/models/models.py
from sqlalchemy import Column, Integer, String, DateTime, Boolean, ForeignKey, Text, Date
from sqlalchemy.orm import relationship
from app.core.database import Base
from datetime import datetime


class Doador(Base):
    __tablename__ = "doadores"

    id = Column(Integer, primary_key=True, index=True)
    nome = Column(String(255), nullable=False, index=True)
    cpf = Column(String(14), unique=True, nullable=False, index=True)
    email = Column(String(255), unique=True, nullable=False)
    telefone = Column(String(20), nullable=False)
    data_nascimento = Column(Date, nullable=False)
    endereco = Column(Text, nullable=True)
    tipo_sanguineo = Column(String(5), nullable=False)
    ativo = Column(Boolean, default=True)
    data_cadastro = Column(DateTime, default=datetime.utcnow)
    data_atualizacao = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relacionamento com resultados
    resultados = relationship("Resultado", back_populates="doador")


class Resultado(Base):
    __tablename__ = "resultados"

    id = Column(Integer, primary_key=True, index=True)
    doador_id = Column(Integer, ForeignKey("doadores.id"), nullable=False)
    data_coleta = Column(Date, nullable=False)
    data_resultado = Column(DateTime, default=datetime.utcnow)

    # Exames básicos
    hemoglobina = Column(String(50), nullable=True)
    hematocrito = Column(String(50), nullable=True)
    leucocitos = Column(String(50), nullable=True)
    plaquetas = Column(String(50), nullable=True)

    # Exames sorológicos
    hiv = Column(String(20), nullable=True)
    hepatite_b = Column(String(20), nullable=True)
    hepatite_c = Column(String(20), nullable=True)
    sifilis = Column(String(20), nullable=True)
    chagas = Column(String(20), nullable=True)
    htlv = Column(String(20), nullable=True)

    # Status geral
    status = Column(String(20), default="PENDENTE")  # PENDENTE, APROVADO, REJEITADO
    observacoes = Column(Text, nullable=True)

    # Metadados
    data_cadastro = Column(DateTime, default=datetime.utcnow)
    data_atualizacao = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relacionamento com doador
    doador = relationship("Doador", back_populates="resultados")