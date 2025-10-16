# PNCP Scraping API

API para scraping automatizado de editais do Portal Nacional de Contratações Públicas (PNCP).

## Descricao

Esta aplicação coleta automaticamente dados de licitações públicas do PNCP, processa e armazena em formato JSON estruturado, disponibilizando uma API REST para consulta dos dados.

## Funcionalidades

- **Scraping Automatizado**: Coleta diária de editais via Selenium
- **Dados Estruturados**: Armazenamento em JSON organizado por data
- **API Segura**: Autenticação via API Key
- **Documentação Automática**: Swagger UI integrado
- **Docker Ready**: Pronto para deploy com Docker
- **Deploy no Render**: Configurado para rodar na nuvem

## Arquitetura

```
├── api/                    # Endpoints e modelos da API
│   ├── routes.py          # Rotas da API
│   ├── models.py          # Modelos Pydantic
│   └── auth.py            # Autenticação
├── scrapers/              # Scrapers do PNCP
│   ├── scrap_inicial.py   # Scraping inicial
│   ├── scrap_licitacao.py # Scraping detalhado
│   └── retrier.py         # Sistema de retry
├── services/              # Serviços da aplicação
│   ├── scraping_service.py # Orquestração do scraping
│   └── json_service.py     # Manipulação de JSONs
├── utils/                 # Utilitários
│   ├── config.py          # Configurações
│   └── logger.py          # Sistema de logs
├── docs/                  # Dados salvos
│   ├── editais/           # JSONs de editais
│   └── itens/             # JSONs de itens
├── main.py               # Aplicação FastAPI
├── Dockerfile            # Configuração Docker
└── requirements.txt      # Dependências Python
```

## Instalacao Local

### Pré-requisitos

- Python 3.11+
- Chrome/Chromium instalado
- ChromeDriver

### Passo a Passo

1. **Clone o repositório**
```bash
git clone <seu-repositorio>
cd mcp
```

2. **Crie um ambiente virtual**
```bash
python -m venv venv
source venv/bin/activate  # Linux/Mac
# ou
venv\Scripts\activate  # Windows
```

3. **Instale as dependências**
```bash
pip install -r requirements.txt
```

4. **Configure as variáveis de ambiente**
```bash
cp .env.example .env
# Edite o arquivo .env com suas configurações
```

5. **Execute a aplicação**
```bash
python main.py
# ou
uvicorn main:app --reload
```

A API estará disponível em: `http://localhost:8000`

Documentação Swagger: `http://localhost:8000/docs`

## Executar com Docker

```bash
# Build da imagem
docker build -t pncp-api .

# Executar container
docker run -p 8000:8000 --env-file .env pncp-api
```

## Endpoints da API

### Health Check
```
GET /api/v1/
```
Verifica se a API está funcionando (não requer autenticação)

### Listar Editais
```
GET /api/v1/editais?data=2024-10-16
Headers: X-API-Key: sua-chave-aqui
```
Lista editais de uma data específica ou os mais recentes

### Listar Datas Disponíveis
```
GET /api/v1/editais/datas
Headers: X-API-Key: sua-chave-aqui
```
Lista todas as datas com dados disponíveis

### Status do Scraping
```
GET /api/v1/scraping/status
Headers: X-API-Key: sua-chave-aqui
```
Retorna o status atual do scraping

### Executar Scraping Manual
```
POST /api/v1/scraping/run
Headers: X-API-Key: sua-chave-aqui
```
Executa o scraping manualmente (pode demorar)

## Autenticacao

Todos os endpoints (exceto health check) requerem autenticação via header `X-API-Key`.

Configure sua API key no arquivo `.env`:
```
API_KEY=sua-chave-secreta-aqui
```

Exemplo de requisição:
```bash
curl -H "X-API-Key: sua-chave-secreta-aqui" http://localhost:8000/api/v1/editais
```

## Configuracao

As configurações são feitas através do arquivo `.env`:

```env
# API
API_KEY=sua-chave-secreta
API_PORT=8000

# Scraping
CHROME_DRIVER_PATH=/usr/bin/chromedriver
HEADLESS_MODE=true

# Storage
DOCS_PATH=./docs
```

## Estrutura dos Dados JSON

### Editais
```json
{
  "metadata": {
    "data_extracao": "2024-10-16T10:30:00",
    "total_editais": 150,
    "data_referencia": "2024-10-16"
  },
  "editais": [
    {
      "id_pncp": "12345",
      "edital": "Pregão 001/2024",
      "modalidade": "Pregão Eletrônico",
      "orgao": "Prefeitura Municipal",
      "valor": 150000.50,
      "cidade": "São Paulo",
      "estado": "SP",
      "objeto": "Compra de equipamentos"
    }
  ]
}
```

## Deploy no Render

1. **Conecte seu repositório ao Render**

2. **Configure as variáveis de ambiente**

3. **Deploy automático** será acionado a cada push

## Scraping Automatico

O scraping pode ser configurado para rodar automaticamente:

- Configure `SCRAPING_ENABLED=true` no `.env`
- Defina o horário em `SCRAPING_HOUR=2` (padrão: 02:00)

## Logs

Logs são salvos em:
- Console (formato colorido)
- Arquivos em `logs/app_YYYY-MM-DD.log`
- Rotação diária automática
- Retenção de 30 dias

## Tecnologias

- **FastAPI**: Framework web moderno e rápido
- **Selenium**: Automação do navegador para scraping
- **BeautifulSoup**: Parsing de HTML
- **Pandas**: Processamento de dados
- **Pydantic**: Validação de dados
- **Loguru**: Sistema de logs

## Licenca

Este projeto é de código aberto.

## Contribuindo

Contribuições são bem-vindas! Sinta-se à vontade para abrir issues e pull requests.

## Contato

Para dúvidas e sugestões, abra uma issue no repositório.

