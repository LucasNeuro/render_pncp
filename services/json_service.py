"""
Serviço para manipular arquivos JSON
"""

import json
from datetime import date, datetime
from pathlib import Path
from typing import List, Dict, Optional
from utils.config import settings
from utils.logger import logger


class JSONService:
    """Serviço para salvar e ler dados em JSON"""
    
    def __init__(self):
        self.editais_path = Path(settings.editais_path)
        self.itens_path = Path(settings.itens_path)
        
        # Garante que os diretórios existem
        self.editais_path.mkdir(parents=True, exist_ok=True)
        self.itens_path.mkdir(parents=True, exist_ok=True)
    
    def _get_filename(self, data: date = None) -> str:
        """Gera nome do arquivo baseado na data"""
        if data is None:
            data = date.today()
        return f"{data.isoformat()}.json"
    
    def save_editais(self, editais: List[Dict], data: date = None) -> Path:
        """
        Salva editais em arquivo JSON
        
        Args:
            editais: Lista de dicionários com dados dos editais
            data: Data para o nome do arquivo (usa hoje se None)
            
        Returns:
            Path do arquivo salvo
        """
        filename = self._get_filename(data)
        filepath = self.editais_path / filename
        
        # Prepara estrutura do JSON
        data_json = {
            "metadata": {
                "data_extracao": datetime.now().isoformat(),
                "total_editais": len(editais),
                "data_referencia": data.isoformat() if data else date.today().isoformat()
            },
            "editais": editais
        }
        
        # Salva arquivo
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data_json, f, ensure_ascii=False, indent=2)
        
        logger.info(f"Editais salvos: {filepath} ({len(editais)} editais)")
        return filepath
    
    def save_itens(self, itens: List[Dict], data: date = None) -> Path:
        """
        Salva itens em arquivo JSON
        
        Args:
            itens: Lista de dicionários com dados dos itens
            data: Data para o nome do arquivo (usa hoje se None)
            
        Returns:
            Path do arquivo salvo
        """
        filename = self._get_filename(data)
        filepath = self.itens_path / filename
        
        # Prepara estrutura do JSON
        data_json = {
            "metadata": {
                "data_extracao": datetime.now().isoformat(),
                "total_itens": len(itens),
                "data_referencia": data.isoformat() if data else date.today().isoformat()
            },
            "itens": itens
        }
        
        # Salva arquivo
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data_json, f, ensure_ascii=False, indent=2)
        
        logger.info(f"Itens salvos: {filepath} ({len(itens)} itens)")
        return filepath
    
    def load_editais(self, data: date = None) -> Optional[Dict]:
        """
        Carrega editais de arquivo JSON
        
        Args:
            data: Data do arquivo a carregar (usa hoje se None)
            
        Returns:
            Dicionário com os dados ou None se não existir
        """
        filename = self._get_filename(data)
        filepath = self.editais_path / filename
        
        if not filepath.exists():
            logger.warning(f"Arquivo de editais não encontrado: {filepath}")
            return None
        
        with open(filepath, 'r', encoding='utf-8') as f:
            data_json = json.load(f)
        
        logger.info(f"Editais carregados: {filepath}")
        return data_json
    
    def load_itens(self, data: date = None) -> Optional[Dict]:
        """
        Carrega itens de arquivo JSON
        
        Args:
            data: Data do arquivo a carregar (usa hoje se None)
            
        Returns:
            Dicionário com os dados ou None se não existir
        """
        filename = self._get_filename(data)
        filepath = self.itens_path / filename
        
        if not filepath.exists():
            logger.warning(f"Arquivo de itens não encontrado: {filepath}")
            return None
        
        with open(filepath, 'r', encoding='utf-8') as f:
            data_json = json.load(f)
        
        logger.info(f"Itens carregados: {filepath}")
        return data_json
    
    def list_available_dates(self, tipo: str = "editais") -> List[str]:
        """
        Lista datas disponíveis de arquivos JSON
        
        Args:
            tipo: "editais" ou "itens"
            
        Returns:
            Lista de datas (formato ISO) disponíveis
        """
        path = self.editais_path if tipo == "editais" else self.itens_path
        
        datas = []
        for arquivo in path.glob("*.json"):
            # Remove extensão .json
            data_str = arquivo.stem
            datas.append(data_str)
        
        return sorted(datas, reverse=True)  # Mais recentes primeiro
    
    def get_latest_file(self, tipo: str = "editais") -> Optional[Dict]:
        """
        Retorna o arquivo mais recente
        
        Args:
            tipo: "editais" ou "itens"
            
        Returns:
            Dicionário com os dados do arquivo mais recente ou None
        """
        datas = self.list_available_dates(tipo)
        
        if not datas:
            logger.warning(f"Nenhum arquivo de {tipo} encontrado")
            return None
        
        data_mais_recente = date.fromisoformat(datas[0])
        
        if tipo == "editais":
            return self.load_editais(data_mais_recente)
        else:
            return self.load_itens(data_mais_recente)


# Instância global do serviço
json_service = JSONService()

