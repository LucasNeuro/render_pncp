"""
Serviço para orquestrar o scraping e salvar em JSON
"""

from datetime import datetime, date
from typing import Dict, Optional
from utils.logger import logger
from utils.config import settings
from services.json_service import json_service
import pandas as pd


class ScrapingService:
    """Serviço para gerenciar o processo de scraping"""
    
    def __init__(self):
        self.is_running = False
        self.last_run: Optional[datetime] = None
        self.last_status: Optional[str] = None
        self.total_editais: int = 0
        self.total_itens: int = 0
    
    def get_status(self) -> Dict:
        """Retorna o status atual do scraping"""
        return {
            "is_running": self.is_running,
            "last_run": self.last_run.isoformat() if self.last_run else None,
            "last_status": self.last_status,
            "total_editais": self.total_editais,
            "total_itens": self.total_itens
        }
    
    async def run_scraping(self) -> Dict:
        """
        Executa o processo completo de scraping
        
        Returns:
            Dicionário com resultado da execução
        """
        if self.is_running:
            return {
                "success": False,
                "message": "Scraping já está em execução"
            }
        
        self.is_running = True
        logger.info("Iniciando processo de scraping...")
        
        try:
            # Importa aqui para evitar problemas circulares
            from scrapers.scrap_inicial import EditalScraper
            from scrapers.scrap_licitacao import WebScraper
            from scrapers.retrier import ScraperRetrier
            
            # Scraping inicial
            logger.info("Executando scraping inicial...")
            scraper_inicial = EditalScraper()
            scraper_inicial.scrap_all_edital_ata()
            
            # Scraping detalhado
            logger.info("Executando scraping detalhado...")
            web_scraper = WebScraper()
            web_scraper.del_files()
            
            runner = ScraperRetrier(tries=10, delay=10, exceptions=(Exception,))
            runner.run()
            
            # Converte CSVs para JSON
            web_scraper.convert_to_json()
            
            # Processar CSVs e converter para JSON
            logger.info("Processando dados...")
            editais_data = self._processar_editais()
            itens_data = self._processar_itens()
            
            # Salvar JSONs
            logger.info("Salvando dados em JSON...")
            json_service.save_editais(editais_data)
            json_service.save_itens(itens_data)
            
            # Atualizar status
            self.last_run = datetime.now()
            self.last_status = "success"
            self.total_editais = len(editais_data)
            self.total_itens = len(itens_data)
            
            logger.info(f"Scraping concluído! {self.total_editais} editais, {self.total_itens} itens")
            
            return {
                "success": True,
                "message": f"Scraping concluído com sucesso",
                "total_editais": self.total_editais,
                "total_itens": self.total_itens
            }
            
        except Exception as e:
            logger.error(f"Erro no scraping: {str(e)}")
            self.last_run = datetime.now()
            self.last_status = "error"
            
            return {
                "success": False,
                "message": f"Erro no scraping: {str(e)}"
            }
        
        finally:
            self.is_running = False
    
    def _processar_editais(self) -> list:
        """Processa dados de editais e retorna lista de dicionários"""
        try:
            # Ler CSV bruto de editais2 e converter para lista de dicts
            csv_path = os.path.join(settings.docs_path, "editais2.csv")
            if os.path.exists(csv_path):
                df = pd.read_csv(csv_path)
                return df.to_dict('records')
            
            return []
            
        except Exception as e:
            logger.error(f"Erro ao processar editais: {str(e)}")
            return []
    
    def _processar_itens(self) -> list:
        """Processa dados de itens e retorna lista de dicionários"""
        try:
            # Ler CSV bruto de itens e converter para lista de dicts
            csv_path = os.path.join(settings.docs_path, "itens.csv")
            if os.path.exists(csv_path):
                df = pd.read_csv(csv_path)
                return df.to_dict('records')
            
            return []
            
        except Exception as e:
            logger.error(f"Erro ao processar itens: {str(e)}")
            return []


# Instância global do serviço
scraping_service = ScrapingService()

