import os
import re
import unicodedata
import psycopg2
import psycopg2.extras
from pathlib import Path
from dotenv import load_dotenv
from openai import OpenAI
from concurrent.futures import ThreadPoolExecutor, as_completed

load_dotenv()

# Configuração do Banco de Dados
DB_URL = os.environ.get("DATABASE_URL")
if not DB_URL:
    raise ValueError("A variável de ambiente DATABASE_URL não está definida no arquivo .env")
OUTPUT_DIR = Path(__file__).parent / "output_md"

# Configuração LLM
client = OpenAI()

def fetch_posts():
    """Busca todas as linhas da tabela linkedin_posts."""
    conn = None
    try:
        conn = psycopg2.connect(DB_URL)
        cursor = conn.cursor(cursor_factory=psycopg2.extras.DictCursor)
        cursor.execute("SELECT * FROM public.linkedin_posts;")
        return cursor.fetchall()
    except Exception as e:
        print(f"Erro ao conectar ao banco de dados: {e}")
        return []
    finally:
        if conn:
            conn.close()

def slugify(value):
    """Normaliza a string, converte para minúsculas, remove caracteres não-alfanuméricos e espaços para hífens."""
    if not value:
        return "sem-titulo"
    value = str(value)
    value = unicodedata.normalize('NFKD', value).encode('ascii', 'ignore').decode('ascii')
    value = re.sub(r'[^\w\s-]', '', value.lower())
    return re.sub(r'[-\s]+', '-', value).strip('-_')

def generate_llm_slug(post):
    """Pede ao LLM para gerar um slug baseado no conteúdo."""
    text = post.get('post_text') or post.get('assunto') or post.get('author_name') or "post"
    text_preview = text[:1000] # Limite para não gastar muitos tokens
    
    prompt = f"""
Você é um especialista em organizar anotações.
Analise o texto abaixo e gere um "slug" (nome de arquivo amigável) muito curto, de 3 a 5 palavras, que resuma o assunto principal abordado.
Retorne APENAS o slug, usando letras minúsculas e hifens separando as palavras. Não use acentos nem pontuação.
Exemplo: dicas-de-python-para-dados

Texto:
{text_preview}
"""
    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": prompt}],
            max_tokens=20,
            temperature=0.3
        )
        return slugify(response.choices[0].message.content.strip())
    except Exception as e:
        print(f"Erro ao gerar slug via LLM: {e}")
        return slugify(text[:50])

def create_markdown_file(post):
    """Cria um arquivo markdown para um único registro do banco."""
    post_id = post.get('id', 'unknown')
    
    # Determina a base para o nome do arquivo usando LLM
    slug = generate_llm_slug(post)
    file_name = f"linkedin-saved-{slug}-{post_id}.md"
    file_path = OUTPUT_DIR / file_name
    
    md_content = f"# LinkedIn Post: {post_id}\n\n"
    
    # Itera sobre todas as colunas e adiciona ao markdown
    for key, value in post.items():
        if value is not None:
            # Formata campos de texto longos como blocos de texto
            if isinstance(value, str) and '\n' in value:
                md_content += f"## {key.capitalize()}\n\n```text\n{value}\n```\n\n"
            else:
                md_content += f"**{key.capitalize()}:** {value}\n\n"
    
    with open(file_path, "w", encoding="utf-8") as f:
        f.write(md_content)

def main():
    """Loop principal de extração."""
    print("Iniciando agente de extração...")
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    
    posts = fetch_posts()
    if not posts:
        print("Nenhum post encontrado ou falha na conexão.")
        return
        
    print(f"Encontrados {len(posts)} posts. Gerando arquivos markdown (via LLM)...")
    
    # Executa de forma concorrente para acelerar as chamadas à API
    with ThreadPoolExecutor(max_workers=10) as executor:
        futures = {executor.submit(create_markdown_file, post): post for post in posts}
        for i, future in enumerate(as_completed(futures), 1):
            if i % 50 == 0:
                print(f"Processados {i}/{len(posts)} posts...")
            try:
                future.result()
            except Exception as e:
                print(f"Erro ao processar post: {e}")
                
    print(f"Sucesso! {len(posts)} arquivos criados em {OUTPUT_DIR}")

if __name__ == "__main__":
    main()
