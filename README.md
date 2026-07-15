# Brasileirão Data Pipeline

Pipeline ETL completo em Python que consome dados reais da API [Football-Data.org](https://www.football-data.org/), realiza tratamento com Pandas, armazena os dados em um banco relacional MySQL e executa consultas SQL analíticas sobre o Campeonato Brasileiro Série A.

---

## Sobre o Projeto

O objetivo deste projeto é demonstrar, na prática, o ciclo completo de um pipeline de dados:

**Extract → Transform → Load → Analytics**

Os dados são extraídos em tempo real da API pública Football-Data.org, tratados e padronizados com Pandas, e carregados em um banco de dados relacional MySQL modelado especificamente para análises esportivas (classificação, saldo de gols, aproveitamento, etc).

### Objetivos técnicos demonstrados

- Consumo de APIs REST com tratamento de erros e rate limiting
- Transformação e limpeza de dados com Pandas
- Modelagem de banco de dados relacional (normalização, chaves primárias/estrangeiras)
- Operações de Load com transações e prevenção de duplicidade (upsert)
- Consultas SQL analíticas (JOIN, GROUP BY, HAVING, funções de agregação)
- Logging estruturado e tratamento de exceções
- Gestão de configuração segura via variáveis de ambiente
- Organização de projeto e código limpo (PEP8, type hints, docstrings)

---

## Tecnologias Utilizadas

| Tecnologia | Uso no projeto |
|---|---|
| **Python 3.13** | Linguagem principal do pipeline |
| **Requests** | Consumo da API Football-Data.org |
| **Pandas** | Transformação e limpeza dos dados |
| **MySQL** | Armazenamento relacional dos dados |
| **mysql-connector-python** | Driver de conexão com o MySQL |
| **python-dotenv** | Gestão de variáveis de ambiente (.env) |
| **Logging** (biblioteca padrão) | Rastreabilidade da execução do pipeline |
| **Git** | Controle de versão |

---

##  Arquitetura

O projeto é organizado em camadas com responsabilidades bem definidas:

```
Football-Data.org API
        │
        ▼
   [EXTRACT]   → busca dados via API e salva JSON bruto em data/raw/
        │
        ▼
   [TRANSFORM] → limpa, padroniza e estrutura os dados com Pandas
        │
        ▼
   [LOAD]      → insere os dados no MySQL, com transações e upsert
        │
        ▼
   [ANALYTICS] → executa consultas SQL analíticas e exibe no terminal
```

| Camada | Responsabilidade | Localização |
|---|---|---|
| **API Layer** | Comunicação com a API externa | `src/api/` |
| **ETL Layer** | Extract, Transform e Load | `src/etl/` |
| **Data Layer** | Conexão e schema do banco | `src/database/`, `database/` |
| **Analytics Layer** | Consultas e exibição de estatísticas | `src/analytics/` |

---

## Estrutura de Pastas

```
brasileirao-data-pipeline/
│
├── data/
│   ├── raw/                  # JSON bruto extraído da API
│   └── processed/            # Dados já tratados (CSV)
│
├── database/
│   ├── schema.sql            # Script de criação do banco (DDL)
│   └── queries.sql           # Consultas analíticas documentadas
│
├── logs/
│   └── pipeline.log          # Log de execução do pipeline
│
├── src/
│   ├── api/
│   │   └── football_api.py   # Cliente HTTP da API Football-Data.org
│   ├── database/
│   │   └── connection.py     # Gerenciamento de conexão com o MySQL
│   ├── etl/
│   │   ├── extract.py        # Extração dos dados da API
│   │   ├── transform.py      # Tratamento e limpeza com Pandas
│   │   └── load.py           # Carga no MySQL com transações
│   ├── analytics/
│   │   └── analytics.py      # Consultas analíticas e relatórios
│   ├── utils/
│   │   └── logger.py         # Configuração centralizada de logging
│   ├── config.py             # Leitura de variáveis de ambiente
│   └── main.py                # Orquestrador do pipeline completo
│
├── .env.example               # Modelo de variáveis de ambiente
├── .gitignore
├── requirements.txt
└── README.md
```

---

## Modelo do Banco de Dados

O banco foi modelado com 4 tabelas relacionadas, seguindo princípios de normalização — dados calculados (como classificação e saldo de gols) **não são armazenados**, e sim derivados dinamicamente via consultas SQL, evitando inconsistência.

```
competicoes (1) ──── (N) rodadas (1) ──── (N) jogos (N) ──── (1) times
                                                  │
                                                  └──── (1) times (visitante)
```

### Tabelas

**`competicoes`** — dados da competição (ex: Brasileirão Série A, temporada)
**`times`** — times participantes (nome, sigla)
**`rodadas`** — rodadas da competição, vinculadas a uma competição
**`jogos`** — partidas, com placar, data, status e times mandante/visitante

### Decisões de modelagem

- **Duas colunas de time em `jogos`** (`time_casa_id` e `time_visitante_id`), ambas referenciando `times`, em vez de uma tabela associativa genérica — o mandante e o visitante têm papéis semanticamente diferentes no futebol (ex: aproveitamento em casa).
- **`ON DELETE RESTRICT` em `times`**: impede excluir um time que já possui jogos vinculados, preservando a integridade histórica dos dados.
- **`ON DELETE CASCADE` em `rodadas`**: excluir uma rodada remove automaticamente seus jogos associados.
- **Coluna `id_api`** em `times`, `competicoes` e `jogos`: guarda o identificador original da API, usado para evitar duplicidade em reprocessamentos (upsert).
- **Constraint `CHECK`**: impede que um time jogue contra si mesmo.
- **Constraint `UNIQUE`** em `(rodada_id, time_casa_id, time_visitante_id)`: evita duplicar o mesmo confronto na mesma rodada.

O script completo de criação está em [`database/schema.sql`](database/schema.sql).

---

## Fluxo ETL

### 1. Extract (`src/etl/extract.py`)
Consome o endpoint de partidas do Brasileirão na API Football-Data.org e salva o JSON bruto (sem nenhum tratamento) em `data/raw/`, com timestamp no nome do arquivo para rastreabilidade.

### 2. Transform (`src/etl/transform.py`)
Lê o JSON bruto mais recente e, utilizando Pandas:
- Separa os dados em 4 conjuntos (competição, times, rodadas, jogos)
- Remove times duplicados
- Converte datas de string ISO para `datetime`
- Trata partidas futuras (placar nulo para jogos ainda não realizados)

### 3. Load (`src/etl/load.py`)
Insere os dados no MySQL respeitando a ordem de dependência das chaves estrangeiras (competição → times → rodadas → jogos), traduzindo os IDs da API para os IDs internos do banco. Toda a operação roda dentro de uma única transação (rollback automático em caso de erro), e usa `INSERT ... ON DUPLICATE KEY UPDATE` para evitar duplicidade em reprocessamentos.

### 4. Analytics (`src/analytics/analytics.py`)
Executa consultas SQL analíticas (classificação, melhor ataque, melhor defesa, média de gols por rodada) e exibe os resultados formatados no terminal, usando Pandas para renderização das tabelas.

---

##  Como Executar

### Pré-requisitos

- Python 3.13+
- MySQL Server (local ou via XAMPP)
- Conta gratuita na [Football-Data.org](https://www.football-data.org/client/register) (para obter o token de API)

### 1. Clone o repositório

```bash
git clone https://github.com/SEU_USUARIO/brasileirao-data-pipeline.git
cd brasileirao-data-pipeline
```

### 2. Crie e ative o ambiente virtual

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# Linux/Mac
source venv/bin/activate
```

### 3. Instale as dependências

```bash
pip install -r requirements.txt
```

### 4. Configure as variáveis de ambiente

```bash
cp .env.example .env
```

Edite o arquivo `.env` com suas credenciais do MySQL e o token da API Football-Data.org.

### 5. Crie o banco de dados

Execute o script `database/schema.sql` no seu MySQL (via MySQL Workbench, phpMyAdmin ou linha de comando):

```bash
mysql -u root -p < database/schema.sql
```

### 6. Execute o pipeline

```bash
python -m src.etl.extract      # Extrai os dados da API
python -m src.etl.transform    # Trata os dados com Pandas
python -m src.etl.load         # Carrega no MySQL
```

### 7. Veja as estatísticas

```bash
python -m src.analytics.analytics
```

---

## Exemplos de Consultas

O arquivo [`database/queries.sql`](database/queries.sql) contém todas as consultas analíticas documentadas, incluindo:

- Classificação completa do campeonato (pontos, vitórias, saldo de gols)
- Ranking de melhor ataque e melhor defesa
- Média de gols por rodada
- Time com mais vitórias / mais derrotas
- Times com aproveitamento acima de 50% (exemplo de uso de `HAVING`)

**Exemplo — Classificação (trecho):**

```sql
SELECT
    t.nome AS time,
    SUM(r.pontos) AS pontos,
    SUM(r.gols_marcados) - SUM(r.gols_sofridos) AS saldo_gols
FROM ( ... ) AS r
JOIN times t ON t.id = r.time_id
GROUP BY t.nome
ORDER BY pontos DESC, saldo_gols DESC;
```

---

## Melhorias Futuras

- Automatizar a execução periódica do pipeline (ex: agendamento via cron/Task Scheduler)
- Adicionar testes automatizados (pytest) para as funções de transformação
- Criar uma camada de visualização (dashboard simples com Streamlit ou Flask)
- Adicionar suporte a múltiplas temporadas/competições
- Implementar cache local para reduzir chamadas à API (rate limiting)

---

##  Autor

Desenvolvido como projeto de portfólio.

**[Jose Miguel]**
[LinkedIn](https://linkedin.com/in/seu-usuario) • [GitHub](https://github.com/SEU_USUARIO)