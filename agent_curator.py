import os
import shutil
from pathlib import Path
from dotenv import load_dotenv
from openai import OpenAI
import time

load_dotenv()

client = OpenAI(api_key=os.environ.get("OPENAI_API_KEY"))

SOURCE_DIR = Path(__file__).parent / "output_md"
DISCARD_DIR = Path(__file__).parent / "output_md_discarded"

def is_content_useful(file_content: str) -> bool:
    """
    Usa LLM para avaliar se o conteúdo é útil ou apenas um "clickbait" vazio.
    Retorna True se for útil, False se for inútil.
    """
    # Para economizar tokens e evitar rate limits, vamos analisar apenas os primeiros 1000 caracteres, 
    # o que é mais do que suficiente para pegar a essência do post.
    content_preview = file_content[:1000] 
    
    prompt = f"""
Você é um curador de conteúdo extremamente rigoroso.
Sua tarefa é avaliar se a postagem do LinkedIn abaixo contém valor real e útil para leitura por si só.

Você DEVE considerar o conteúdo como INÚTIL (retornar FALSE) se alguma das seguintes condições for verdadeira:
1. É um "clickbait" que promete uma lista (ex: "10 projetos", "5 dicas", "3 ferramentas") mas os itens dessa lista NÃO estão presentes no texto (geralmente porque dependiam de um PDF/carrossel ausente).
2. O texto promete compartilhar links, repositórios, ferramentas ou materiais, mas não há nenhum link real ou nome acessível no texto.
3. O texto foi cortado no meio de uma frase importante, não entregando o que prometeu.
4. É apenas uma chamada vazia ("olhem esse material bacana") mas o material em si não está ali.

Caso contrário, se o texto tiver reflexões completas, opiniões, uma história completa com início/meio/fim, ou fornecer as informações e links prometidos, considere ÚTIL (retornar TRUE).

Retorne APENAS a palavra TRUE ou FALSE. Nenhuma outra palavra ou pontuação.

Conteúdo da postagem:
{content_preview}
"""
    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": prompt}],
            max_tokens=10,
            temperature=0.0
        )
        result = response.choices[0].message.content.strip().upper()
        return result == "TRUE"
    except Exception as e:
        print(f"Erro na API LLM (Rate Limit/Outros): {e}")
        # Retorna False para forçar que o arquivo não seja movido, ou True para manter?
        # É melhor retornar None para indicar falha e tentar novamente.
        return None

def process_file(file_path):
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            content = f.read()
            
        is_useful = is_content_useful(content)
        
        # Retry logic rudimentar para rate limits
        retries = 0
        while is_useful is None and retries < 3:
            time.sleep(2)
            is_useful = is_content_useful(content)
            retries += 1
            
        if is_useful is False:
            # Move o arquivo para a pasta de descarte
            dest_path = DISCARD_DIR / file_path.name
            shutil.move(str(file_path), str(dest_path))
            return False # Retorna False se não for útil
        return True # Retorna True se for útil ou se der erro após 3 tentativas
    except Exception as e:
        print(f"Erro ao manipular arquivo {file_path.name}: {e}")
        return True

def main():
    print("Iniciando Agente Curador...")
    if not SOURCE_DIR.exists():
        print(f"Pasta {SOURCE_DIR.name} não encontrada.")
        return
        
    DISCARD_DIR.mkdir(parents=True, exist_ok=True)
    
    files = list(SOURCE_DIR.glob("*.md"))
    if not files:
        print("Nenhum arquivo markdown encontrado para analisar.")
        return
        
    print(f"Analisando {len(files)} arquivos de forma sequencial para respeitar limites da API...")
    discarded_count = 0
    
    for i, f in enumerate(files, 1):
        try:
            is_useful = process_file(f)
            if not is_useful:
                discarded_count += 1
        except Exception as e:
            print(f"Erro na execução sequencial: {e}")
            
        time.sleep(0.2) # Pausa de 200ms para manter TPM bem abaixo de 200k
        
        if i % 50 == 0:
            print(f"Analisados {i}/{len(files)} arquivos...")
            
    print(f"\n--- Curadoria Concluída! ---")
    print(f"Total de arquivos inúteis movidos para '{DISCARD_DIR.name}': {discarded_count}")
    print(f"Arquivos úteis mantidos em '{SOURCE_DIR.name}': {len(files) - discarded_count}")

if __name__ == "__main__":
    main()
