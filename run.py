"""
Script para executar a API PNCP Scraping
"""

import uvicorn
from utils.config import settings

if __name__ == "__main__":
    print("Iniciando API PNCP Scraping...")
    print(f"Ambiente: {settings.environment}")
    print(f"Porta: {settings.api_port}")
    print(f"URL: http://localhost:{settings.api_port}")
    print(f"Documentacao: http://localhost:{settings.api_port}/docs")
    print("-" * 50)
    
    uvicorn.run(
        "main:app",
        host=settings.api_host,
        port=settings.api_port,
        reload=settings.environment == "development",
        log_level="info"
    )
