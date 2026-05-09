import psycopg2
from dotenv import load_dotenv
import os

load_dotenv()

# Configuração do Banco de Dados
DB_URL = os.environ.get("DATABASE_URL")
try:
    conn = psycopg2.connect(DB_URL)
    cursor = conn.cursor()
    cursor.execute("SELECT column_name FROM information_schema.columns WHERE table_name = 'linkedin_posts'")
    print("Columns:", cursor.fetchall())
except Exception as e:
    print("Error:", e)
