# saved-posts-organizer

Um agente inteligente que extrai, processa e organiza posts de conteudo salvos em um banco PostGres usando IA (LLM) para curação automática de conteúdo.

## 🎯 O que faz

1. **Extração** (`agent.py`): Busca posts salvos de um banco de dados PostgreSQL
2. **Organização**: Gera nomes de arquivo amigáveis (slugs) usando LLM para resumir o conteúdo
3. **Exportação**: Cria arquivos Markdown organizados com metadados dos posts
4. **Curação** (`agent_curator.py`): Filtra automaticamente conteúdo de baixa qualidade (clickbaits, conteúdo incompleto)

## 📋 Estrutura do Projeto

```
scrap-linkedin-saveds/
├── agent.py                 # Agente principal de extração e organização
├── agent_curator.py         # Agente de curação e filtragem de conteúdo
├── test_db.py              # Script para teste de conexão com banco de dados
├── requirements.txt         # Dependências Python
├── output_md/              # Posts processados e úteis (em Markdown)
└── output_md_discarded/    # Posts descartados por falta de qualidade
```

## 🛠️ Instalação

### Pré-requisitos

- Python 3.8+
- PostgreSQL com tabela `linkedin_posts` já populada
- Chave de API OpenAI

### Passos

1. Clone ou configure o projeto em seu diretório

2. Instale as dependências:
```bash
pip install -r requirements.txt
```

3. Configure as variáveis de ambiente criando um arquivo `.env`:
```bash
DATABASE_URL=postgresql://user:password@host:5432/database
OPENAI_API_KEY=sk-...
```

## 🚀 Como Usar

### 1. Extrair e Organizar Posts
```bash
python agent.py
```

Este script irá:
- Conectar ao banco de dados PostgreSQL
- Buscar todos os posts da tabela `linkedin_posts`
- Gerar um slug descritivo para cada post usando LLM (modelo `gpt-4o-mini`)
- Criar arquivos Markdown em `output_md/` com o formato: `linkedin-saved-{slug}-{id}.md`

### 2. Curar e Filtrar Conteúdo
```bash
python agent_curator.py
```

Este script irá:
- Analisar todos os arquivos Markdown em `output_md/`
- Usar LLM para avaliar se cada post contém conteúdo útil
- Mover posts de baixa qualidade para `output_md_discarded/`

**Critérios de Descarte:**
- Clickbaits que prometem listas mas os itens não estão presentes
- Posts que prometem links/repositórios mas não os contêm
- Conteúdo cortado no meio de frases importantes
- Chamadas vazias sem o material em questão

### 3. Testar Conexão com Banco
```bash
python test_db.py
```

Verifica se a conexão com PostgreSQL está funcionando corretamente.

## 📊 Esquema do Banco de Dados

A tabela `linkedin_posts` deve conter pelo menos:

| Campo | Tipo | Descrição |
|-------|------|-----------|
| id | INTEGER | ID único do post |
| post_text | TEXT | Conteúdo completo do post |
| assunto | VARCHAR | Assunto/título do post |
| author_name | VARCHAR | Nome do autor |
| ... | ... | Outros campos (timestamp, URLs, etc) |

## 📝 Formato de Saída (Markdown)

Os arquivos gerados seguem este padrão:

```markdown
# LinkedIn Post: 12345

**Author Name:** João Silva

**Assunto:** Dicas de Machine Learning

## Post Text

```text
Compartilho 5 dicas que transformaram meu trabalho com dados...
```

**Created At:** 2026-05-09 10:30:00
```

## 🤖 Tecnologias

- **OpenAI GPT-4o-mini**: Para geração de slugs e curação de conteúdo
- **PostgreSQL**: Banco de dados com posts
- **Python**: Linguagem principal
  - `psycopg2`: Driver PostgreSQL
  - `python-dotenv`: Gerenciamento de variáveis de ambiente
  - `openai`: Cliente da API OpenAI

## ⚙️ Configurações

### Modelo LLM
Por padrão, usa `gpt-4o-mini` para otimizar custo/performance. Pode ser alterado nos scripts.

### Limite de Tokens
- Geração de slug: máximo 20 tokens
- Avaliação de curação: máximo 10 tokens (economiza tokens e evita rate limits)

### Processamento
- `agent.py`: Usa ThreadPoolExecutor para processamento paralelo
- `agent_curator.py`: Processamento sequencial com retry de 3 tentativas em caso de rate limit

## 🔧 Troubleshooting

| Problema | Solução |
|----------|---------|
| `DATABASE_URL não está definida` | Verifique o arquivo `.env` e confirme o PostgreSQL está rodando |
| `Rate limit da OpenAI` | O script tenta novamente até 3 vezes com delay de 2 segundos |
| `Nenhum arquivo markdown encontrado` | Execute `agent.py` primeiro para gerar os arquivos |
| Conexão com banco recusada | Confirme credenciais PostgreSQL e se o servidor está acessível |

## 📈 Métricas de Performance

- Tempo médio por post: ~2-3 segundos (incluindo chamada LLM)
- Economia de tokens com limite de 1000 caracteres por preview
- Processamento paralelo para aceleração

 
