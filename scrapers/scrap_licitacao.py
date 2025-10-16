from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.chrome.options import Options
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from bs4 import BeautifulSoup
from utils.config import settings
from typing import Union

import time
import pandas as pd
import os
import numpy as np
import time
import os
import math
import re
import json
from datetime import date, timedelta


class WebScraper:
    def __init__(self, partes=None, indice=None):
        self.driver_path = settings.chrome_driver_path
        self.driver = None
        self.partes = partes
        self.indice = indice
        self.errado = []

    def init_driver(self):
        chrome_options = Options()
        chrome_options.add_argument("--headless")  # Sempre em modo headless
        chrome_options.add_argument("--disable-gpu")
        chrome_options.add_argument("--window-size=1920x1080")
        chrome_options.add_argument("--disable-dev-shm-usage")
        chrome_options.add_argument("--disable-extensions")
        chrome_options.add_argument("--disable-logging")
        chrome_options.add_argument("--disable-web-security")
        chrome_options.add_argument("--allow-running-insecure-content")

        # Preferências de usuário para download e notificações
        prefs = {
            "credentials_enable_service": False,
            "profile.password_manager_enabled": False,
            "profile.default_content_setting_values.notifications": 2
            
        }
        chrome_options.add_experimental_option("prefs", prefs)

        try:
            service = Service(ChromeDriverManager().install())
            self.driver = webdriver.Chrome(service=service, options=chrome_options)
        except Exception as e:
            # Fallback: tenta sem service
            self.driver = webdriver.Chrome(options=chrome_options)

    def get_page(self, url):
        self.url = url
        self.driver.get(self.url)
        start_time = time.time()

        try:
            #Aguarde o combobox estar presente na página
            combobox = WebDriverWait(self.driver, 25).until(
                EC.presence_of_element_located((By.XPATH, "//*[@id='main-content']/pncp-item-detail/div/div[2]"))
            )
            end_time = time.time()
            print(f"Página carregada com sucesso em {end_time - start_time:.2f} segundos!")
            #time.sleep(5)
            return True

        except:
            # Se o combobox não for encontrado, verifique se há mensagem de erro na página
            try:
                erro_mensagem = WebDriverWait(self.driver, 5).until(
                    EC.presence_of_element_located((By.XPATH, "//span[contains(text(), 'Ocorreu um problema ao buscar os dados')]"))
                )

                if erro_mensagem:
                    
                    print(f"Erro: Mensagem de erro detectada na página: {self.url}")
                    self.append_to_csv(pd.DataFrame({"Erro_URL": [self.url]}), os.path.join(settings.docs_path, "erros.csv"))
                    end_time = time.time()
                    print(f"Página retornou mensagem de erro. {end_time - start_time:.2f} segundos!")

                    return False
            
            except:

                print(f"Erro: Elemento principal não encontrado e mensagem de erro detectada. {self.url}")
                end_time = time.time()
                print(f"Página não carregou (sem erro e sem sucesso). {end_time - start_time:.2f} segundos!")
            
            return False

    def fetch_page(self):
        """Acessa a página e retorna o conteúdo do elemento <main>."""
        try:
            
              # Aguarda o carregamento completo da página
            element = self.driver.find_element(By.ID, "main")
            self.html_content = element.get_attribute("outerHTML")
            self.soup = BeautifulSoup(self.html_content, 'html.parser')
            #time.sleep(1)
        except Exception as e:
            print(f"Erro ao acessar a página: {e}")
            return None

    def scrape(self,url):
        """Executa o processo completo de scraping."""
        self.carregar_id()
        self.incrementar_id()
        #self.get_page(url)
        if self.get_page(url) != False:

            try:
                self.fetch_page()
                editais = self.scrap_texto()
                itens = self.scrap_tabela()
                self.append_to_csv(editais, os.path.join(settings.docs_path, "editais2.csv"))
                self.append_to_csv(itens, os.path.join(settings.docs_path, "itens.csv"))

            except Exception as e:
                print(f"Erro no scrape {e}")
    
    def concatenate_links(self, file_path: str) -> list:
        """
        Lê um arquivo CSV, extrai os valores da coluna 'Link_Li' e concatena com a URL base.

        :param file_path: Caminho para o arquivo CSV.
        :return: Lista de links concatenados.
        """
        try:
            # Lendo o arquivo CSV
            df = pd.read_csv(file_path)

            # Verificando se a coluna 'Link_Li' existe
            if 'Link_Li' not in df.columns:
                raise ValueError("A coluna 'Link_Li' não foi encontrada no arquivo CSV.")

            # Concatenando os caminhos com a URL base
            base_url = "https://pncp.gov.br/app"
            urls = [base_url + path for path in df['Link_Li'].dropna()]
            
            if self.partes != None:
                urls = self.obter_parte(urls, self.partes, self.indice)
             
            return urls

        except Exception as e:
            print(f"Erro ao processar o arquivo CSV: {e}")
            return []
    
    def concatenate_links2(self, file_path: str, file_path2) -> list:
        """
        Lê um arquivo CSV, extrai os valores da coluna 'Link_Li' e concatena com a URL base.

        :param file_path: Caminho para o arquivo CSV.
        :return: Lista de links concatenados.
        """
    
        try:
            if os.path.exists(file_path2):

                # Lendo o arquivo CSV
                lista_links = self.obter_links_pendentes(file_path, file_path2)

                # Concatenando os caminhos com a URL base
                base_url = "https://pncp.gov.br/app"
                urls = [base_url + path for path in lista_links if path]
                
                if self.partes != None:
                    urls = self.obter_parte(urls, self.partes, self.indice)
                    
                return urls
            else:

                return self.concatenate_links(file_path)


        except Exception as e:
            print(f"Erro ao processar o arquivo CSV: {e}")

    def obter_links_pendentes(self, file_path_editais: str, file_path_editais2: str) -> list:
        """
        Lê os arquivos CSV para identificar os links correspondentes aos IDs que ainda não foram baixados.

        :param file_path_editais: Caminho para o arquivo editais.csv (contém os IDs necessários e os links).
        :param file_path_editais2: Caminho para o arquivo editais2.csv (contém os IDs já baixados).
        :return: Lista de links correspondentes aos IDs pendentes.
        """
        try:
            # Lendo o arquivo editais.csv para obter os IDs necessários e os links
            df_editais = pd.read_csv(file_path_editais, dtype=str)
            
            if 'ID_PNCP' not in df_editais.columns or 'Link_Li' not in df_editais.columns:
                raise ValueError("As colunas 'ID_PNCP' ou 'Link_Li' não foram encontradas no arquivo editais.csv.")

            # Pegando todos os IDs necessários e seus links correspondentes
            ids_para_links = df_editais.set_index('ID_PNCP')['Link_Li'].dropna()

            # Lendo o arquivo editais2.csv para obter os IDs já baixados
            df_editais2 = pd.read_csv(file_path_editais2, dtype=str, sep=';')#, encoding_errors="replace")
            if 'ID_PNCP' not in df_editais2.columns:
                raise ValueError("A coluna 'ID_PNCP' não foi encontrada no arquivo editais2.csv.")

            # Pegando todos os IDs já baixados
            ids_baixados = set(df_editais2['ID_PNCP'].dropna())

            # Filtrando apenas os links cujos IDs ainda não foram baixados
            links_pendentes = ids_para_links.loc[~ids_para_links.index.isin(ids_baixados)].tolist()

            return links_pendentes

        except Exception as e:
            print(f"Erro ao processar os arquivos CSV: {e}")
            return []
        
    def read_all(self):
        self.init_driver()  # Inicializa o driver Selenium

        urls = self.concatenate_links2(os.path.join(settings.editais_path, "editais.csv"), os.path.join(settings.docs_path, "editais2.csv"))  # Carrega as URLs


        for url in urls:
            print(f"Processando URL: {url}")
            self.scrape(url)  # Processa a URL


        self.driver.quit()

    """
    Funções para interagir com a página
    """

    def input_(self, value="50"):
        try:
            # Aguarde o combobox estar presente na página
            combobox = WebDriverWait(self.driver, 10).until(
                EC.presence_of_element_located((By.XPATH, "//div[@role='combobox' and contains(@class, 'ng-input')]"))
            )

            # Role o combobox para a visão usando scrollIntoView
            self.driver.execute_script("arguments[0].scrollIntoView(true);", combobox)
            
            # Clique no combobox usando JavaScript para evitar bloqueios
            self.driver.execute_script("arguments[0].click();", combobox)
            
            # Aguarde um pequeno tempo para garantir que o campo esteja ativo
            time.sleep(2)

            # Localizar o campo de entrada (input) dentro do combobox
            input_field = self.driver.find_element(By.XPATH, "//div[@role='combobox']//input")
            
            # Role o campo de entrada para a visão, caso necessário
            self.driver.execute_script("arguments[0].scrollIntoView(true);", input_field)
            
            # Limpar o campo, digitar o valor e pressionar Enter
            input_field.clear()
            input_field.send_keys(value)
            input_field.send_keys(Keys.RETURN)
            time.sleep(1)

        except Exception as e:
            print(f"Error selecting and typing value: valor 50 {e}")
    
    def clicar_proximo(self):
        try:
            # Aguarde o botão "Próxima Página" estar presente na página
            next_button = WebDriverWait(self.driver, 10).until(
                EC.presence_of_element_located((By.ID, "btn-next-page"))
            )

            # Role o botão para a visão usando scrollIntoView
            self.driver.execute_script("arguments[0].scrollIntoView(true);", next_button)
            
            # Clique no botão usando JavaScript para evitar bloqueios
            self.driver.execute_script("arguments[0].click();", next_button)
            
            # Aguarde um pequeno tempo para garantir que a página processe o clique
            return False

        except Exception as e:
            print(f"Erro ao clicar no botão 'Próxima Página': {e}")
            return True
    
    def clicar_segundo_combobox(self):
        try:
            # Aguarde até que pelo menos dois comboboxes estejam presentes na página
            WebDriverWait(self.driver, 10).until(
                EC.presence_of_all_elements_located((By.XPATH, "(//div[@role='combobox' and contains(@class, 'ng-input')])"))
            )

            # Captura todos os comboboxes na página
            comboboxes = self.driver.find_elements(By.XPATH, "(//div[@role='combobox' and contains(@class, 'ng-input')])")

            if len(comboboxes) < 2:
                print("Erro: Menos de dois comboboxes encontrados.")
                return
            
            # Seleciona o segundo combobox (índice 1, pois listas começam do 0)
            segundo_combobox = comboboxes[1]

            # Rolagem para o combobox ficar visível
            self.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", segundo_combobox)
            time.sleep(5)  # Pequena espera para garantir que a rolagem foi concluída

            # Verifica se está clicável antes de interagir
            if segundo_combobox.is_displayed() and segundo_combobox.is_enabled():
                segundo_combobox.click()
            else:
                # Se não estiver clicável, tenta um clique via JavaScript
                self.driver.execute_script("arguments[0].click();", segundo_combobox)
            
                    # Contar o número de opções na lista
            opcoes = self.driver.find_elements(By.XPATH, "//div[@role='option']")
            tamanho_lista = len(opcoes)
            return tamanho_lista

        except Exception as e:
            print(f"Erro ao clicar no segundo combobox: {e}")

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
    
    def obter_texto_paginacao(self):
        try:
            # Localizar o elemento pelo CSS_SELECTOR
            elemento = self.driver.find_element(By.CSS_SELECTOR, "div.pagination-information")
            # Capturar e retornar o texto
            texto = elemento.text.strip()
            return texto

        except Exception as e:
            print(f"Erro ao capturar o texto da paginação: {e}")
            return None

    def extrair_ultimo_numero(self):
        texto_paginacao = self.obter_texto_paginacao()
        if texto_paginacao:
            numeros = re.findall(r'\d+', texto_paginacao)  # Encontra todos os números no texto
            return int(numeros[-1]) if numeros else None  # Retorna o último número como inteiro
        return None  # Retorna None caso não consiga encontrar

    def vezes_50_cabe_em(self):
        numero = self.extrair_ultimo_numero()
        if numero is not None:
            quantidade = math.ceil(numero / 50)  # Arredonda para cima
            total = quantidade * 50  # Calcula o total
            return quantidade
        return None  # Caso não tenha número válido


    """
    Funções para fazer o scrape dos blocos
    """

    def scrap_texto(self):
        data = []
        local = self.arruma_texto(self.local(self.soup))
        orgao = self.arruma_texto(self.orgao(self.soup))
        unidade_compradora = self.arruma_texto(self.unidade_compradora(self.soup))
        modalidade_contratacao = self.arruma_texto(self.modalidade_contratacao(self.soup))
        amparo_legal = self.arruma_texto(self.amparo_legal(self.soup))
        tipo = self.arruma_texto(self.tipo(self.soup))
        modo_disputa = self.arruma_texto(self.modo_disputa(self.soup))
        resgistro_preco = self.arruma_texto(self.resgistro_preco(self.soup))
        data_divul_pncp = self.arruma_texto(self.data_divul_pncp(self.soup))
        situacao = self.arruma_texto(self.situacao(self.soup))
        inicio_recebimento = self.arruma_texto(self.inicio_recebimento(self.soup))
        fim_recebimento = self.arruma_texto(self.fim_recebimento(self.soup))
        id_pncp = self.arruma_texto(self.id_pncp(self.soup))
        fonte = self.arruma_texto(self.fonte(self.soup))
        conteudo_objeto = self.arruma_texto(self.conteudo_objeto(self.soup))
        valor = self.arruma_texto(self.valor(self.soup))
        #extrair_paginacao = self.extrair_paginacao(self.soup)

        data.append({'ID':self.id,
                     'Local':local,
                     'Orgao':orgao,
                     'Unidade_Compradora':unidade_compradora,
                     'Modalidade_Contratacao':modalidade_contratacao,
                     'Amparo_Legal':amparo_legal,
                     'Tipo':tipo,
                     'Modo_Disputa':modo_disputa,
                     'Registro_Preco':resgistro_preco,
                     'Data_PNCP':data_divul_pncp,
                     'Situacao':situacao,
                     'Inicio_Recebimento':inicio_recebimento,
                     'Fim_Recebimento':fim_recebimento,
                     'ID_PNCP':id_pncp,
                     'Fonte':fonte,
                     'Objeto':conteudo_objeto,
                     'Valor':valor
                     #'Paginacao':extrair_paginacao,               
                     })
        
        return pd.DataFrame(data)

    def scrap_tabela(self):
        data = []
        
        self.input_()

        inicial = 0
        paginas = self.vezes_50_cabe_em()

        if paginas > 1:
        
            while inicial < paginas:
                self.fetch_page()
                
                tabela = self.extrair_dados_tabela(self.soup)
                
                data.extend(tabela)
                inicial += 1
                self.clicar_proximo()
                time.sleep(2)
        
        else:
            self.fetch_page()
            
            tabela = self.extrair_dados_tabela(self.soup)
            
            data.extend(tabela)
        
        return pd.DataFrame(data)


        
    """
    Funcções para fazer scrape da página
    """
    def local(self, soup):
        try:
            # Locate the <strong> tag with text "Local:"
            local_label = soup.find('strong', string='Local:')
            if local_label:
                # Find the next sibling span and get its text
                return local_label.find_next_sibling('span').get_text(strip=True)
            return np.nan  # Return NaN if "Local" is not found
        except Exception as e:
            print(f"Error: {e}")
            return np.nan

    def orgao(self, soup):
        try:
            # Locate the <strong> tag with text "Órgão:"
            orgao_label = soup.find('strong', string='Órgão:')
            if orgao_label:
                # Find the next sibling span and get its text
                return orgao_label.find_next_sibling('span').get_text(strip=True)
            return np.nan  # Return NaN if "Órgão" is not found
        except Exception as e:
            print(f"Error: {e}")
            return np.nan

    def unidade_compradora(self, soup):
        try:
            # Locate the <span> with text "Unidade compradora:"
            unidade_label = soup.find('span', string=lambda text: text and "Unidade compradora:" in text)
            if unidade_label:
                # Locate the next span (or the required sibling text)
                next_span = unidade_label.find_next('span')
                if next_span:
                    return next_span.get_text(strip=True)
            return np.nan  # Return NaN if "Unidade compradora" is not found
        except Exception as e:
            print(f"Error: {e}")
            return np.nan

    def modalidade_contratacao(self, soup):
        try:
            # Locate the <strong> tag with text "Órgão:"
            orgao_label = soup.find('strong', string='Modalidade da contratação:')
            if orgao_label:
                # Find the next sibling span and get its text
                return orgao_label.find_next_sibling('span').get_text(strip=True)
            return np.nan  # Return NaN if "Órgão" is not found
        except Exception as e:
            print(f"Error: {e}")
            return np.nan

    def amparo_legal(self, soup):
        try:
            # Locate the <strong> tag with text "Órgão:"
            orgao_label = soup.find('strong', string='Amparo legal: ')
            if orgao_label:
                # Find the next sibling span and get its text
                return orgao_label.find_next_sibling('span').get_text(strip=True)
            return np.nan  # Return NaN if "Órgão" is not found
        except Exception as e:
            print(f"Error: {e}")
            return np.nan

    def tipo(self, soup):
        try:
            # Locate the <strong> tag with text "Órgão:"
            orgao_label = soup.find('strong', string='Tipo:')
            if orgao_label:
                # Find the next sibling span and get its text
                return orgao_label.find_next_sibling('span').get_text(strip=True)
            return np.nan  # Return NaN if "Órgão" is not found
        except Exception as e:
            print(f"Error: {e}")
            return np.nan

    def modo_disputa(self, soup):
        try:
            # Locate the <strong> tag with text "Órgão:"
            orgao_label = soup.find('strong', string='Modo de disputa:')
            if orgao_label:
                # Find the next sibling span and get its text
                return orgao_label.find_next_sibling('span').get_text(strip=True)
            return np.nan  # Return NaN if "Órgão" is not found
        except Exception as e:
            print(f"Error: {e}")
            return np.nan

    def resgistro_preco(self, soup):
        try:
            # Locate the <strong> tag with text "Órgão:"
            orgao_label = soup.find('strong', string='Registro de preço: ')
            if orgao_label:
                # Find the next sibling span and get its text
                return orgao_label.find_next_sibling('span').get_text(strip=True)
            return np.nan  # Return NaN if "Órgão" is not found
        except Exception as e:
            print(f"Error: {e}")
            return np.nan
        
    def data_divul_pncp(self, soup):
        try:
            # Locate the <strong> tag with text "Órgão:"
            orgao_label = soup.find('strong', string='Data de divulgação no PNCP:')
            if orgao_label:
                # Find the next sibling span and get its text
                return orgao_label.find_next_sibling('span').get_text(strip=True)
            return np.nan  # Return NaN if "Órgão" is not found
        except Exception as e:
            print(f"Error: {e}")
            return np.nan

    def situacao(self, soup):
        try:
            # Locate the <strong> tag with text "Órgão:"
            orgao_label = soup.find('strong', string='Situação:')
            if orgao_label:
                # Find the next sibling span and get its text
                return orgao_label.find_next_sibling('span').get_text(strip=True)
            return np.nan  # Return NaN if "Órgão" is not found
        except Exception as e:
            print(f"Error: {e}")
            return np.nan

    def inicio_recebimento(self, soup):
        try:
            # Locate the <strong> tag with text "Órgão:"
            orgao_label = soup.find('strong', string='Data de início de recebimento de propostas:')
            if orgao_label:
                # Find the next sibling span and get its text
                return orgao_label.find_next_sibling('span').get_text(strip=True)
            return np.nan  # Return NaN if "Órgão" is not found
        except Exception as e:
            print(f"Error: {e}")
            return np.nan

    def fim_recebimento(self, soup):
        try:
            # Locate the <strong> tag with text "Órgão:"
            orgao_label = soup.find('strong', string='Data fim de recebimento de propostas:')
            if orgao_label:
                # Find the next sibling span and get its text
                return orgao_label.find_next_sibling('span').get_text(strip=True)
            return np.nan  # Return NaN if "Órgão" is not found
        except Exception as e:
            print(f"Error: {e}")
            return np.nan

    def id_pncp(self, soup):
        try:
            # Locate the <strong> tag with text "Órgão:"
            orgao_label = soup.find('strong', string='Id contratação PNCP:')
            if orgao_label:
                # Find the next sibling span and get its text
                return orgao_label.find_next_sibling('span').get_text(strip=True)
            return np.nan  # Return NaN if "Órgão" is not found
        except Exception as e:
            print(f"Error: {e}")
            return np.nan

    def fonte(self, soup):
        try:
            # Locate the <strong> tag with text "Órgão:"
            orgao_label = soup.find('strong', string='Fonte: ')
            if orgao_label:
                # Find the next sibling span and get its text
                return orgao_label.find_next_sibling('span').get_text(strip=True)
            return np.nan  # Return NaN if "Órgão" is not found
        except Exception as e:
            print(f"Error: {e}")
            return np.nan

    def conteudo_objeto(self, soup):
        try:
            # Localiza a tag <strong> com o texto "Objeto:"
            objeto_label = soup.find('strong', string='Objeto:')
            if objeto_label:
                # Localiza a próxima tag <span> com a classe "conteudo-objeto"
                objeto_conteudo = objeto_label.find_next('span', class_='conteudo-objeto')
                if objeto_conteudo:
                    return objeto_conteudo.get_text(strip=True)
            return np.nan  # Retorna NaN se o conteúdo do objeto não for encontrado
        except Exception as e:
            print(f"Error: {e}")
            return np.nan

    def valor(self, soup):
        try:
            # Locate the <strong> tag with text "Órgão:"
            orgao_label = soup.find('strong', string=' VALOR TOTAL ESTIMADO DA COMPRA ')
            if orgao_label:
                # Find the next sibling span and get its text
                return orgao_label.find_next_sibling('span').get_text(strip=True)
            return np.nan  # Return NaN if "Órgão" is not found
        except Exception as e:
            print(f"Error: {e}")
            return np.nan
        
    def extrair_paginacao(self, soup):
        try:
            # Localizar a tag <div> com a classe específica
            paginacao_div = soup.find('div', class_='pagination-information d-none d-sm-flex')
            if paginacao_div:
                # Retornar o texto contido no <div>
                return paginacao_div.get_text(strip=True)
            return np.nan  # Retorna NaN se a tag não for encontrada
        except Exception as e:
            print(f"Error: {e}")
            return np.nan

    def extrair_dados_tabela(self, soup):
        try:
            # Localizar todas as linhas da tabela
            linhas = soup.find_all('datatable-body-row')
            tabela_dados = []

            # Iterar sobre cada linha para extrair os dados das células
            for linha in linhas:
                # Encontrar todas as células dentro da linha
                celulas = linha.find_all('datatable-body-cell')
                # Extrair o texto de cada célula e remover espaços desnecessários
                dados_linha = [self.arruma_texto(celula.get_text(strip=True)) for celula in celulas]

                # Verifica se a primeira célula contém apenas números
                if not dados_linha[0].isdigit():
                    continue
                # Adicionar os dados da linha à tabela
                dados_linha.insert(0, self.id)

                tabela_dados.append(dados_linha[:-1])

            return tabela_dados
        except Exception as e:
            print(f"Error: {e}")
            return []
    
    """
    Salvar em txt append e apagar
    """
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
                dataframe.to_csv(file, index=False, header=write_header, sep=";")#, encoding="utf-8")
            
        except Exception as e:
            print(f"Erro ao adicionar os dados ao arquivo: {e}")
    
    def carregar_id(self):
        try:
            with open(os.path.join(settings.docs_path, "id.txt"), "r") as arquivo:
                conteudo = arquivo.read().strip()  # Lê e remove espaços extras
                if conteudo.isdigit():  # Verifica se é um número
                    self.id = int(conteudo)  # Converte para inteiro
                else:
                    raise ValueError("O conteúdo do arquivo não é um número válido.")
        except FileNotFoundError:
            print("Erro: Arquivo id.txt não encontrado.")
        except ValueError as e:
            print(f"Erro: {e}")
    
    def incrementar_id(self):
        """Adiciona +1 ao ID e salva no arquivo id.txt"""
        if self.id is not None:
            self.id += 1  # Incrementa o ID
            try:
                with open(os.path.join(settings.docs_path, "id.txt"), "w") as arquivo:
                    arquivo.write(str(self.id))  # Salva o novo ID no arquivo
            except Exception as e:
                print(f"Erro ao salvar o ID: {e}")


    def capturar_hrefs_download(driver, timeout=10):
        """
        Captura todos os hrefs dos links com aria-label="Fazer download",
        exceto aqueles que terminam com "false".
        
        :param driver: instância do WebDriver
        :param timeout: tempo máximo de espera (em segundos) até que os elementos apareçam
        :return: lista de strings contendo as URLs válidas
        """
        try:
            # Aguarda até que pelo menos um <a aria-label="Fazer download"> esteja presente
            elementos = WebDriverWait(driver, timeout).until(
                EC.presence_of_all_elements_located(
                    (By.XPATH, "//a[@aria-label='Fazer download']")
                )
            )
            
            hrefs = []
            for el in elementos:
                href = el.get_attribute("href")
                if not href:
                    continue
                # ignora se os últimos 5 caracteres forem "false"
                if href[-5:].lower() == "false":
                    continue
                hrefs.append(href)
            
            return hrefs

        except Exception as e:
            print(f"❌ Erro ao capturar hrefs de download: {e}")
            return []

    def obter_parte(self, lista, partes, parte):
        """
        Divide uma lista em um número especificado de partes e retorna a parte desejada.

        Parâmetros:
        lista (list): A lista de entrada.
        partes (int): O número total de partes desejadas.
        parte (int): O índice da parte desejada (1 para a primeira, 2 para a segunda, etc.).

        Retorna:
        list: A fatia correspondente da lista.
        """
        if partes < 1:
            raise ValueError("O número de partes deve ser pelo menos 1.")
        if not (1 <= parte <= partes):
            raise ValueError(f"O valor de 'parte' deve estar entre 1 e {partes}.")

        tamanho = len(lista)
        tamanho_parte = math.ceil(tamanho / partes)

        inicio = (parte - 1) * tamanho_parte
        fim = min(parte * tamanho_parte, tamanho)  # Garante que não ultrapasse o tamanho da lista

        return lista[inicio:fim]
    
    def clear_csv_data(self, file_path: str, encoding: str = 'utf-8') -> None:
        """
        Apaga todas as linhas de um arquivo CSV, exceto o cabeçalho.

        Args:
            file_path: caminho para o arquivo .csv
            encoding: codificação do arquivo (padrão 'utf-8')
        """
        # Lê apenas a primeira linha (cabeçalho)
        with open(file_path, 'r', encoding=encoding, newline='') as f:
            header = f.readline()
            if not header:
                # Se o arquivo estiver vazio, nada a fazer
                return

        # Reabre em modo escrita, sobrescrevendo todo o conteúdo
        with open(file_path, 'w', encoding=encoding, newline='') as f:
            f.write(header)

    def del_files(self):
        self.clear_csv_data(os.path.join(settings.docs_path, "editais2.csv"))
        self.clear_csv_data(os.path.join(settings.docs_path, "itens.csv"))
    
    def convert_to_json(self):
        """Converte CSVs finais para JSON estruturado"""
        try:
            # Converte editais2.csv para JSON
            editais_csv = os.path.join(settings.docs_path, "editais2.csv")
            if os.path.exists(editais_csv):
                df_editais = pd.read_csv(editais_csv)
                editais_data = df_editais.to_dict('records')
                
                json_editais = {
                    "metadata": {
                        "data_extracao": pd.Timestamp.now().isoformat(),
                        "total_editais": len(editais_data),
                        "data_referencia": (date.today() - timedelta(days=1)).isoformat(),
                        "fonte": "PNCP - Portal Nacional de Contratações Públicas",
                        "tipo": "detalhado"
                    },
                    "editais": editais_data
                }
                
                json_filename = os.path.join(settings.docs_path, "editais_detalhado.json")
                with open(json_filename, 'w', encoding='utf-8') as f:
                    json.dump(json_editais, f, ensure_ascii=False, indent=2)
                
                print(f"Editais detalhados salvos em JSON: {json_filename}")
            
            # Converte itens.csv para JSON
            itens_csv = os.path.join(settings.docs_path, "itens.csv")
            if os.path.exists(itens_csv):
                df_itens = pd.read_csv(itens_csv)
                itens_data = df_itens.to_dict('records')
                
                json_itens = {
                    "metadata": {
                        "data_extracao": pd.Timestamp.now().isoformat(),
                        "total_itens": len(itens_data),
                        "data_referencia": (date.today() - timedelta(days=1)).isoformat(),
                        "fonte": "PNCP - Portal Nacional de Contratações Públicas",
                        "tipo": "itens"
                    },
                    "itens": itens_data
                }
                
                json_filename = os.path.join(settings.docs_path, "itens_detalhado.json")
                with open(json_filename, 'w', encoding='utf-8') as f:
                    json.dump(json_itens, f, ensure_ascii=False, indent=2)
                
                print(f"Itens detalhados salvos em JSON: {json_filename}")
                
        except Exception as e:
            print(f"Erro ao converter para JSON: {e}")




if __name__ == "__main__":


    scraper = WebScraper()
    scraper.read_all()
