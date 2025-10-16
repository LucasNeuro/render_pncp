from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from bs4 import BeautifulSoup
import time
import pandas as pd
from datetime import date, timedelta
import os
import re
import json

from utils.config import settings

from typing import Union

class EditalScraper:

    def __init__(self):
        """Inicializa o scraper com as configurações do Selenium."""
        self.driver_path = settings.chrome_driver_path
        
        self.driver = None
        self.url = "https://pncp.gov.br/app/editais?q=&status=recebendo_proposta&pagina=1&tam_pagina=100"
        self.url_ata = "https://pncp.gov.br/app/atas?q=&pagina=1&tam_pagina=100"

    def configure_driver(self):
        """Configura o driver do Selenium."""
        chrome_options = Options()
        chrome_options.add_argument("--disable-gpu")
        chrome_options.add_argument("--no-sandbox")
        chrome_options.add_argument("--headless")  # Sempre em modo headless
        chrome_options.add_argument("--disable-dev-shm-usage")
        chrome_options.add_argument("--disable-extensions")
        chrome_options.add_argument("--disable-logging")
        chrome_options.add_argument("--disable-web-security")
        chrome_options.add_argument("--allow-running-insecure-content")
        
        # Usa ChromeDriverManager para baixar automaticamente o driver
        try:
            service = Service(ChromeDriverManager().install())
            self.driver = webdriver.Chrome(service=service, options=chrome_options)
        except Exception as e:
            # Fallback: tenta sem service
            self.driver = webdriver.Chrome(options=chrome_options)

    def fetch_page(self, filename):
        """Acessa a página e retorna o conteúdo do elemento <main>."""
        try:
            if "editais" in filename:
                self.driver.get(self.url)
            else:
                self.driver.get(self.url_ata)
            time.sleep(5)  # Aguarda o carregamento completo da página
            element = self.driver.find_element(By.ID, "main")
            html_content = element.get_attribute("outerHTML")
            return html_content
        except Exception as e:
            print(f"Erro ao acessar a página: {e}")
            return None
    
    def ensure_utf8(self,
        s: Union[str, bytes],
        errors: str = "replace",
        fallback_encoding: str = "latin-1"
    ) -> str:
        if isinstance(s, bytes):
            try:
                return s.decode("utf-8")
            except UnicodeDecodeError:
                return s.decode(fallback_encoding, errors) \
                        .encode("utf-8", errors) \
                        .decode("utf-8", errors)
        elif isinstance(s, str):
            return s.encode("utf-8", errors).decode("utf-8", errors)
        else:
            raise TypeError(f"Esperado str ou bytes, recebeu {type(s)}")
    
    def remove_caracters(self, text): 
        """
        Remove caracteres indesejados do texto.
        Atualmente remove aspas duplas (").
        """
        return text.replace('"', '')


    def corrigir_quebras_em_aspas(self, text):
        """
        Remove quebras de linha (\n ou \r\n) que ocorrem dentro de campos entre aspas duplas.
        Útil para tratar CSVs com campos multilinha.
        """
        # Remove quebras de linha entre aspas (campos multilinha)
        return re.sub(r'(".*?)(\r?\n)(.*?")', lambda m: m.group(1) + ' ' + m.group(3), text, flags=re.DOTALL)
    
    def remove_newlines(self, text):
        """
        Remove quebras de linha simples (\n ou \r\n) de dentro de campos isolados.
        """
        return text.replace('\n', ' ').replace('\r', '')
    
    def troca_ponto_virgula_por_virgula(self, texto):
        """
        Substitui todos os pontos e vírgulas (;) por vírgulas (,) no texto.
        """
        return texto.replace(';', ',')
    
    def arruma_texto(self, texto):
        t = self.ensure_utf8(texto)
        t = self.remove_caracters(t)
        t = self.corrigir_quebras_em_aspas(t)
        t = self.troca_ponto_virgula_por_virgula(t)
        t = self.remove_newlines(t)
        return t
        
    def parse_page(self,html_content):
        """Faz o parse do conteúdo HTML e extrai informações relevantes."""
        soup = BeautifulSoup(html_content, 'html.parser')

        # Seleciona os elementos principais com a classe `br-list`
        #br_lists = soup.find_all("div", class_="br-list")
        br_lists = soup.find_all("pncp-items-list")[0]

        containers = br_lists.find_all("a", class_="br-item")

        data = []

        for container in containers:

            # Extraia os campos desejados (ajuste de acordo com a estrutura)
            raw_href = container.attrs.get("href", None)
            link_li = self.ensure_utf8(raw_href) if raw_href is not None else None

            raw_edital = container.find("div", class_="mb-1 ng-star-inserted").find("strong").get_text(strip=True) if container.find("div", class_="mb-1 ng-star-inserted") else "N/A"
            edital = self.ensure_utf8(raw_edital) if raw_edital is not None else None
            
            raw_id_pncp = container.find("span").get_text(strip=True).replace("Id contratação PNCP:", "").strip() if container.find("span") else "N/A"
            id_pncp = self.ensure_utf8(raw_id_pncp) if raw_id_pncp is not None else None

            # Encontra todos os elementos com a classe "col-auto mb-1"
            col_auto_elements = container.find_all("div", class_="col-auto mb-1")

            raw_modalidade_contratacao = col_auto_elements[0].get_text(strip=True).replace("Modalidade da Contratação:", "").strip() if len(col_auto_elements) > 0 else "N/A"
            modalidade_contratacao = self.ensure_utf8(raw_modalidade_contratacao) if raw_modalidade_contratacao is not None else None

            raw_ultima_atualizacao = col_auto_elements[1].get_text(strip=True).replace("Última Atualização:", "").strip() if len(col_auto_elements) > 1 else "N/A"
            ultima_atualizacao = self.ensure_utf8(raw_ultima_atualizacao) if raw_ultima_atualizacao is not None else None

            raw_orgao = col_auto_elements[2].get_text(strip=True).replace("Órgão:", "").strip() if len(col_auto_elements) > 2 else "N/A"
            orgao = self.ensure_utf8(raw_orgao) if raw_orgao is not None else None

            raw_local = col_auto_elements[3].get_text(strip=True).replace("Local:", "").strip() if len(col_auto_elements) > 3 else "N/A"
            local = self.ensure_utf8(raw_local) if raw_local is not None else None

            # Localiza o elemento <span> que contém o objeto
            # Localiza todos os elementos <span> dentro do container
            span_elements = container.find_all("span")
            # Verifica se existe pelo menos dois elementos <span> e pega o segundo [1]
            raw_objeto = span_elements[3].get_text(strip=True).replace("Objeto:", "").strip() if len(span_elements) > 1 else "N/A"
            objeto = self.ensure_utf8(raw_objeto) if raw_objeto is not None else None

            # Adiciona ao conjunto de dados
            data.append({"Link_Li": self.arruma_texto(link_li), "ID_PNCP": self.arruma_texto(id_pncp),"Edital": self.arruma_texto(edital), "Modalidade":self.arruma_texto(modalidade_contratacao), 'Ultima_Atualizacao':self.arruma_texto(ultima_atualizacao), 'Orgao':self.arruma_texto(orgao), 'Local':self.arruma_texto(local), 'Objeto':self.arruma_texto(objeto)})
            
        # Retorna os dados como DataFrame
        return pd.DataFrame(data)
    
    def take_all(self,filename):
        self.delete_csv(filename)
        self.scrape(filename)
        self.driver.quit()

        while self.find_date(filename) == True:
            self.muda_pagina(filename=filename)
            self.scrape(filename)
        self.keep_only_yesterday(filename)
        self.driver.quit()

    def scrap_all_edital_ata(self):
        filename = os.path.join(settings.docs_path, "editais.csv")
        self.take_all(filename)
        
        # Converte CSV para JSON
        self.convert_csv_to_json(filename)


    def keep_only_yesterday(self, filename , date_column="Ultima_Atualizacao"):
        """
        Remove do CSV todas as linhas cujas datas NÃO sejam de 1 dia atrás.

        Args:
            filename (str): Nome do arquivo CSV. Padrão: 'editais.csv'.
            date_column (str): Nome da coluna de datas no CSV. Padrão: 'Ultima_Atualizacao'.
        """
        try:
            # Leitura do arquivo CSV
            df = pd.read_csv(filename)

            # Converter a coluna de datas para datetime
            df[date_column] = pd.to_datetime(df[date_column], format='%d/%m/%Y', errors='coerce')

            # Filtrar linhas com datas válidas
            df = df.dropna(subset=[date_column])

            # Converter para apenas a data (sem hora)
            df[date_column] = df[date_column].dt.date

            # Data de 1 dia atrás
            yesterday = date.today() - timedelta(days=1)

            # Filtrar apenas as linhas cuja data seja igual a 1 dia atrás
            filtered_df = df[df[date_column] == yesterday]

            # Salvar o DataFrame filtrado de volta ao CSV
            filtered_df.to_csv(filename, index=False,encoding="utf-8-sig")
            print(f"Apenas linhas com a data de 1 dia atrás ({yesterday}) foram mantidas em '{filename}'.")
        except FileNotFoundError:
            print(f"O arquivo '{filename}' não foi encontrado.")
        except Exception as e:
            print(f"Ocorreu um erro ao processar o arquivo '{filename}': {e}")


    def scrape(self, filename):
        """Executa o processo completo de scraping."""
        self.configure_driver()
        try:
            #self.muda_pagina()
            html_content = self.fetch_page(filename)
            if html_content:
                df = self.parse_page(html_content)
                # Salva os dados em um arquivo CSV

                self.append_to_csv(df, filename)
                print(f"Scraping concluído e dados salvos em {filename}")

            else:
                print("Falha ao obter o conteúdo da página.")
        except Exception as e:
            print(f"Erro no scrape {e}")

        #self.driver.quit()

    def append_to_csv(self, dataframe, filename):
        """
        Adiciona os dados de um DataFrame a um arquivo CSV.
        Se o arquivo não existir, ele será criado.
        Caso exista, os dados serão anexados ao final do arquivo.
        
        Args:
            dataframe (pd.DataFrame): DataFrame com os dados a serem adicionados.
            filename (str): Nome do arquivo CSV. Padrão: 'editais.csv'.
        """

        try:
            # Verifica se o arquivo já existe
            with open(filename, 'a', encoding='utf-8', newline='') as file:
                # Adiciona cabeçalho apenas se o arquivo não existir
                write_header = file.tell() == 0
                dataframe.to_csv(file, index=False, header=write_header,encoding="utf-8-sig")
            print(f"Dados adicionados ao arquivo '{filename}' com sucesso.")
        except Exception as e:
            print(f"Erro ao adicionar os dados ao arquivo: {e}")
    
    def muda_pagina(self, acao=1, filename='x'):
        """
        Muda o número da página na URL com base na ação fornecida e seleciona a URL a ser manipulada.

        Args:
            acao (int): 
                - 1 para subir uma página.
                - 0 para descer uma página.
            url_tipo (int): 
                - 1 para trabalhar com `self.url` (editais).
                - 0 para trabalhar com `self.url_ata` (atas).
        """
        from urllib.parse import urlparse, parse_qs, urlencode

        url_to_use = self.url

        # Parseia a URL para manipular os parâmetros
        url_parts = urlparse(url_to_use)
        query_params = parse_qs(url_parts.query)
        pagina_atual = int(query_params.get("pagina", [1])[0])  # Pega a página atual (padrão: 1)

        # Incrementa ou decrementa a página com base em 'acao'
        if acao == 1:  # Subir
            pagina_atual += 1
        elif acao == 0 and pagina_atual > 1:  # Descer, garantindo que não fique menor que 1
            pagina_atual -= 1

        # Atualiza os parâmetros da URL com a nova página
        query_params["pagina"] = [pagina_atual]
        new_query = urlencode(query_params, doseq=True)

        # Reconstrói a URL com a nova página
        self.url = f"{url_parts.scheme}://{url_parts.netloc}{url_parts.path}?{new_query}"
        print(f"URL (editais) atualizada: {self.url}")



    def find_date(self, filename):  # versão classe
        # Leitura do arquivo CSV
        df = pd.read_csv(filename)

        # Transformando a coluna em formato de data
        df['Ultima_Atualizacao'] = pd.to_datetime(df['Ultima_Atualizacao'], format='%d/%m/%Y')

        # Mantendo apenas a data
        df['Ultima_Atualizacao'] = df['Ultima_Atualizacao'].dt.date

        # Salva lista de datas
        self.datas = df['Ultima_Atualizacao'].tolist()

        # Pegando a data mais recente
        self.max_date = max(self.datas)

        # Data de hoje, ontem e dois dias atrás
        hoje = date.today()
        ontem = hoje - timedelta(days=1)
        dois_dias_atras = hoje - timedelta(days=2)

        # Verifica se hoje está em `self.datas`
        if hoje in self.datas:
            print("Data de hoje encontrada na lista.")

        # Verifica se há uma data de mais de ontem (antes de ontem ou dois dias atrás)
        for data in self.datas:
            if data <= dois_dias_atras:
                print(f"Data anterior a ontem encontrada na lista: {data}")
                return False  # Retorna False se há uma data anterior a ontem

        # Se não há nenhuma data anterior a ontem, retorna True
        return True

    def delete_csv(self,filename):
        """
        Apaga o arquivo CSV completamente do sistema de arquivos.
        
        Args:
            filename (str): Nome do arquivo CSV a ser apagado. Padrão: 'editais.csv'.
        """
        try:
            # Verifica se o arquivo existe antes de tentar apagá-lo
            if os.path.exists(filename):
                os.remove(filename)  # Remove o arquivo
                print(f"O arquivo '{filename}' foi apagado com sucesso.")
            else:
                print(f"O arquivo '{filename}' não foi encontrado.")
        except Exception as e:
            print(f"Ocorreu um erro ao tentar apagar o arquivo '{filename}': {e}")
    
    def convert_csv_to_json(self, csv_filename):
        """Converte CSV de editais para JSON estruturado"""
        try:
            if not os.path.exists(csv_filename):
                print(f"Arquivo CSV não encontrado: {csv_filename}")
                return
            
            # Lê o CSV
            df = pd.read_csv(csv_filename)
            
            # Converte para lista de dicionários
            editais_data = df.to_dict('records')
            
            # Cria estrutura JSON
            json_data = {
                "metadata": {
                    "data_extracao": pd.Timestamp.now().isoformat(),
                    "total_editais": len(editais_data),
                    "data_referencia": (date.today() - timedelta(days=1)).isoformat(),
                    "fonte": "PNCP - Portal Nacional de Contratações Públicas"
                },
                "editais": editais_data
            }
            
            # Salva JSON
            json_filename = os.path.join(settings.docs_path, "editais_inicial.json")
            with open(json_filename, 'w', encoding='utf-8') as f:
                json.dump(json_data, f, ensure_ascii=False, indent=2)
            
            print(f"Editais iniciais salvos em JSON: {json_filename}")
            
        except Exception as e:
            print(f"Erro ao converter CSV para JSON: {e}")



if __name__ == "__main__":
    
    scraper = EditalScraper()
    scraper.scrap_all_edital_ata()