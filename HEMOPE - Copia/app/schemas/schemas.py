# app/schemas/schemas.py
from pydantic import BaseModel, EmailStr, ConfigDict # Importe ConfigDict para Pydantic v2
from datetime import date, datetime
from typing import Optional # Importação ESSENCIAL

# --- Schemas para Doador ---

class DoadorBase(BaseModel):
    nome: str
    cpf: str
    email: EmailStr
    telefone: str
    data_nascimento: date
    endereco: Optional[str] = None
    tipo_sanguineo: str


class DoadorCreate(DoadorBase):
    """Schema para criação de um novo doador."""
    pass


class Doador(DoadorBase):
    """Schema para representar um doador (usado em respostas GET, POST, PUT)."""
    id: int
    ativo: bool = True
    data_cadastro: datetime
    data_atualizacao: datetime

    # Correção para Pydantic v2
    model_config = ConfigDict(from_attributes=True) # Anteriormente: class Config: orm_mode = True

# --- Schemas para Resultados ---

class ResultadoBase(BaseModel):
    doador_id: int
    data_coleta: date

    hemoglobina: Optional[str] = None
    hematocrito: Optional[str] = None
    leucocitos: Optional[str] = None
    plaquetas: Optional[str] = None

    hiv: Optional[str] = None
    hepatite_b: Optional[str] = None
    hepatite_c: Optional[str] = None
    sifilis: Optional[str] = None
    chagas: Optional[str] = None
    htlv: Optional[str] = None

    status: Optional[str] = "PENDENTE"

# Schema para criação de Resultado
class ResultadoCreate(ResultadoBase):
    """Schema para criação de um novo resultado de exame."""
    pass

# Schema para atualização de Resultado (apenas campos que podem ser atualizados)
class ResultadoUpdate(BaseModel):
    hemoglobina: Optional[str] = None
    hematocrito: Optional[str] = None
    leucocitos: Optional[str] = None
    plaquetas: Optional[str] = None
    hiv: Optional[str] = None
    hepatite_b: Optional[str] = None
    hepatite_c: Optional[str] = None
    sifilis: Optional[str] = None
    chagas: Optional[str] = None
    htlv: Optional[str] = None
    status: Optional[str] = None # Permitir atualização do status

    model_config = ConfigDict(from_attributes=True)


class Resultado(ResultadoBase):
    """Schema para representar um resultado de exame (usado em respostas GET, POST, PUT)."""
    id: int
    data_resultado: datetime # Data de criação do registro do resultado
    doador: Optional['Doador'] = None # Permite carregar o doador relacionado

    # Correção para Pydantic v2
    model_config = ConfigDict(from_attributes=True) # Anteriormente: class Config: orm_mode = True

# Forward Reference para evitar erro de referência circular
Doador.model_rebuild()
Resultado.model_rebuild()