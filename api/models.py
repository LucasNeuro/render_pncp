"""
Pydantic Models para validação de dados
"""

from datetime import datetime, date
from typing import List, Optional
from pydantic import BaseModel, Field


class ItemEdital(BaseModel):
    """Modelo de um item de licitação"""
    numero: int = Field(..., description="Número do item")
    descricao: str = Field(..., description="Descrição do item")
    quantidade: float = Field(..., description="Quantidade do item")
    valor_unitario: float = Field(..., description="Valor unitário estimado")
    valor_total: float = Field(..., description="Valor total estimado")


class EditalBase(BaseModel):
    """Modelo base de um edital"""
    id_pncp: str = Field(..., description="ID PNCP da licitação")
    edital: str = Field(..., description="Número do edital")
    modalidade: str = Field(..., description="Modalidade de contratação")
    orgao: str = Field(..., description="Órgão responsável")
    unidade_compradora: Optional[str] = Field(None, description="Unidade compradora")
    objeto: str = Field(..., description="Objeto da licitação")
    valor: float = Field(..., description="Valor da licitação")
    cidade: str = Field(..., description="Cidade")
    estado: str = Field(..., description="Estado (UF)")
    link: str = Field(..., description="Link para o edital")


class EditalComItens(EditalBase):
    """Modelo de edital com seus itens"""
    dia_inicio_recebimento: Optional[str] = Field(None, description="Data de início de recebimento")
    hora_inicio_recebimento: Optional[str] = Field(None, description="Hora de início de recebimento")
    dia_fim_recebimento: Optional[str] = Field(None, description="Data de fim de recebimento")
    hora_fim_recebimento: Optional[str] = Field(None, description="Hora de fim de recebimento")
    ultima_atualizacao: str = Field(..., description="Data de última atualização")
    itens: List[ItemEdital] = Field(default_factory=list, description="Lista de itens do edital")


class EditalResponse(BaseModel):
    """Resposta de consulta de edital"""
    success: bool = Field(..., description="Se a operação foi bem sucedida")
    data: Optional[EditalComItens] = Field(None, description="Dados do edital")
    message: Optional[str] = Field(None, description="Mensagem de erro ou sucesso")


class EditaisListResponse(BaseModel):
    """Resposta de listagem de editais"""
    success: bool = Field(..., description="Se a operação foi bem sucedida")
    total: int = Field(..., description="Total de editais")
    data: List[EditalComItens] = Field(default_factory=list, description="Lista de editais")
    message: Optional[str] = Field(None, description="Mensagem de erro ou sucesso")


class ScrapingStatus(BaseModel):
    """Status do scraping"""
    is_running: bool = Field(..., description="Se o scraping está executando")
    last_run: Optional[datetime] = Field(None, description="Data/hora da última execução")
    last_status: Optional[str] = Field(None, description="Status da última execução")
    total_editais: Optional[int] = Field(None, description="Total de editais coletados")
    total_itens: Optional[int] = Field(None, description="Total de itens coletados")


class ScrapingResponse(BaseModel):
    """Resposta de execução de scraping"""
    success: bool = Field(..., description="Se a operação foi bem sucedida")
    status: Optional[ScrapingStatus] = Field(None, description="Status do scraping")
    message: str = Field(..., description="Mensagem de status")


class HealthCheck(BaseModel):
    """Health check da API"""
    status: str = Field(..., description="Status da aplicação")
    timestamp: datetime = Field(default_factory=datetime.now, description="Timestamp da verificação")
    version: str = Field(default="1.0.0", description="Versão da API")
    environment: str = Field(..., description="Ambiente (development/production)")

