"""
Configurações da aplicação usando Pydantic Settings
Carrega variáveis do arquivo .env
"""

import os
from pathlib import Path
from typing import Optional
from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    """Configurações da aplicação"""
    
    # API Configuration
    api_key: str = Field(default="dev-key-12345", env="API_KEY")
    environment: str = Field(default="development", env="ENVIRONMENT")
    api_host: str = Field(default="0.0.0.0", env="API_HOST")
    api_port: int = Field(default_factory=lambda: int(os.getenv("PORT", "8000")))
    
    # Timezone
    timezone: str = Field(default="America/Sao_Paulo", env="TIMEZONE")
    
    # Scraping Configuration
    chrome_driver_path: str = Field(default="chromedriver.exe", env="CHROME_DRIVER_PATH")
    headless_mode: bool = Field(default=True, env="HEADLESS_MODE")
    
    # Storage paths
    docs_path: str = Field(default="./docs", env="DOCS_PATH")
    editais_path: str = Field(default="./docs/editais", env="EDITAIS_PATH")
    itens_path: str = Field(default="./docs/itens", env="ITENS_PATH")
    
    # Database (Futuro - Supabase)
    supabase_url: Optional[str] = Field(default=None, env="SUPABASE_URL")
    supabase_key: Optional[str] = Field(default=None, env="SUPABASE_KEY")
    supabase_service_key: Optional[str] = Field(default=None, env="SUPABASE_SERVICE_KEY")
    
    # Cron Configuration
    scraping_hour: int = Field(default=2, env="SCRAPING_HOUR")
    scraping_enabled: bool = Field(default=False, env="SCRAPING_ENABLED")
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False
    
    def get_base_path(self) -> Path:
        """Retorna o caminho base do projeto"""
        return Path(__file__).parent.parent
    
    def ensure_directories(self):
        """Garante que os diretórios necessários existem"""
        Path(self.docs_path).mkdir(parents=True, exist_ok=True)
        Path(self.editais_path).mkdir(parents=True, exist_ok=True)
        Path(self.itens_path).mkdir(parents=True, exist_ok=True)


# Instância global das configurações
settings = Settings()

# Garante que os diretórios existem ao importar
settings.ensure_directories()

