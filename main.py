"""
API FastAPI para Scraping de Editais PNCP
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from api.routes import router
from utils.config import settings
from utils.logger import logger


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Gerencia o ciclo de vida da aplicação
    """
    # Startup
    logger.info("Iniciando API de Scraping PNCP...")
    logger.info(f"Ambiente: {settings.environment}")
    logger.info(f"Diretorio de dados: {settings.docs_path}")
    
    # Garante que os diretórios existem
    settings.ensure_directories()
    
    yield
    
    # Shutdown
    logger.info("Encerrando API...")


# Cria a aplicação FastAPI
app = FastAPI(
    title="PNCP Scraping API",
    description="""
    API para scraping automatizado de editais do Portal Nacional de Contratações Públicas (PNCP).
    
    ## Funcionalidades
    
    * **Scraping Automatizado**: Coleta diária de editais
    * **Armazenamento JSON**: Dados estruturados em JSON
    * **Consulta de Editais**: Endpoints para buscar editais por data
    * **Autenticação**: Proteção via API Key
    
    ## Autenticação
    
    A API não requer autenticação para uso pessoal.
    """,
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc"
)

# Configuração CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"] if settings.environment == "development" else [],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Inclui as rotas
app.include_router(router, prefix="/api/v1")


# Endpoint raiz
@app.get("/")
async def root():
    """
    Endpoint raiz - redireciona para documentação
    """
    return {
        "message": "PNCP Scraping API",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/api/v1/"
    }


if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "main:app",
        host=settings.api_host,
        port=settings.api_port,
        reload=settings.environment == "development",
        log_level="info"
    )

