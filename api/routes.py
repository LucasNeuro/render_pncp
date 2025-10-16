"""
Rotas da API FastAPI
"""

from datetime import date
from typing import Optional
from fastapi import APIRouter, HTTPException, Query
from api.models import (
    HealthCheck,
    EditaisListResponse,
    ScrapingResponse,
    ScrapingStatus
)
from services.scraping_service import scraping_service
from services.json_service import json_service
from utils.config import settings
from utils.logger import logger

# Router principal
router = APIRouter()


@router.get("/", response_model=HealthCheck, tags=["Health"])
async def health_check():
    """
    Health check da API - não requer autenticação
    """
    return HealthCheck(
        status="healthy",
        environment=settings.environment
    )


@router.get("/editais", response_model=EditaisListResponse, tags=["Editais"])
async def listar_editais(
    data: Optional[str] = Query(None, description="Data no formato YYYY-MM-DD")
):
    """
    Lista todos os editais de uma data específica ou do arquivo mais recente
    """
    try:
        if data:
            # Valida formato da data
            try:
                data_obj = date.fromisoformat(data)
            except ValueError:
                raise HTTPException(status_code=400, detail="Formato de data inválido. Use YYYY-MM-DD")
            
            dados = json_service.load_editais(data_obj)
        else:
            # Busca arquivo mais recente
            dados = json_service.get_latest_file("editais")
        
        if not dados:
            return EditaisListResponse(
                success=False,
                total=0,
                data=[],
                message="Nenhum edital encontrado para a data especificada"
            )
        
        return EditaisListResponse(
            success=True,
            total=dados["metadata"]["total_editais"],
            data=dados["editais"],
            message="Editais carregados com sucesso"
        )
        
    except Exception as e:
        logger.error(f"Erro ao listar editais: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/editais/datas", tags=["Editais"])
async def listar_datas_disponiveis():
    """
    Lista todas as datas disponíveis de editais
    """
    try:
        datas = json_service.list_available_dates("editais")
        return {
            "success": True,
            "total": len(datas),
            "datas": datas
        }
    except Exception as e:
        logger.error(f"Erro ao listar datas: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/scraping/status", response_model=ScrapingResponse, tags=["Scraping"])
async def get_scraping_status():
    """
    Retorna o status atual do scraping
    """
    try:
        status_data = scraping_service.get_status()
        return ScrapingResponse(
            success=True,
            status=ScrapingStatus(**status_data),
            message="Status recuperado com sucesso"
        )
    except Exception as e:
        logger.error(f"Erro ao obter status: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/scraping/run", response_model=ScrapingResponse, tags=["Scraping"])
async def executar_scraping():
    """
    Executa o scraping manualmente
    
    **Atenção:** Esse processo pode demorar vários minutos!
    """
    try:
        resultado = await scraping_service.run_scraping()
        
        if not resultado["success"]:
            return ScrapingResponse(
                success=False,
                message=resultado["message"]
            )
        
        status_data = scraping_service.get_status()
        return ScrapingResponse(
            success=True,
            status=ScrapingStatus(**status_data),
            message=resultado["message"]
        )
        
    except Exception as e:
        logger.error(f"Erro ao executar scraping: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

