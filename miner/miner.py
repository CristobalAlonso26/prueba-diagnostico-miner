import os
import time
import requests
import tempfile
import shutil
import re
import ast
import javalang
from git import Repo

VISUALIZER_URL = os.getenv('VISUALIZER_URL', 'http://localhost:8000')
GITHUB_TOKEN = os.getenv('GITHUB_TOKEN')

def get_headers():
    """Configura los headers para la API de GitHub."""
    headers = {'Accept': 'application/vnd.github.v3+json'}
    if GITHUB_TOKEN:
        headers['Authorization'] = f'token {GITHUB_TOKEN}'
    return headers

def should_miner_run():
    """Consulta al Visualizer si el botón de 'Iniciar Miner' fue presionado."""
    try:
        response = requests.get(f'{VISUALIZER_URL}/api/miner/should-run', timeout=5)
        if response.status_code == 200:
            return response.json().get('should_run', False)
    except Exception as e:
        print(f"Esperando al Visualizer... ({e})")
    return False

def get_top_repositories(language, limit=5):
    """Busca los repositorios más populares en GitHub para un lenguaje dado."""
    print(f"Buscando repositorios top de {language}...")
    url = f"https://api.github.com/search/repositories?q=language:{language}&sort=stars&order=desc&per_page={limit}"
    try:
        response = requests.get(url, headers=get_headers(), timeout=10)
        response.raise_for_status()
        return response.json().get('items', [])
    except Exception as e:
        print(f"Error buscando repositorios: {e}")
        return []

def split_words(name):
    """Divide nombres de funciones basados en convenciones camelCase o snake_case."""
    snake_parts = [p for p in name.split('_') if p]
    
    words = []
    for part in snake_parts:
        camel_parts = re.sub('([A-Z][a-z]+)', r' \1', re.sub('([A-Z]+)', r' \1', part)).split()
        words.extend([w.lower() for w in camel_parts if w])
        
    return words

def extract_python_words(filepath):
    """Lee un archivo Python y extrae palabras de los nombres de sus funciones."""
    words = []
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            tree = ast.parse(f.read())
            for node in ast.walk(tree):
                if isinstance(node, ast.FunctionDef) or isinstance(node, ast.AsyncFunctionDef):
                    if not node.name.startswith('__'):
                        words.extend(split_words(node.name))
    except Exception:
        pass 
    return words

def extract_java_words(filepath):
    """Lee un archivo Java y extrae palabras de los nombres de sus métodos."""
    words = []
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            tree = javalang.parse.parse(f.read())
            for path, node in tree.filter(javalang.tree.MethodDeclaration):
                words.extend(split_words(node.name))
    except Exception:
        pass
    return words

def process_repository(repo_data, language):
    """Clona un repositorio, extrae las palabras y las envía al visualizer."""
    repo_url = repo_data['clone_url']
    repo_name = repo_data['full_name']
    temp_dir = tempfile.mkdtemp()
    
    print(f"Procesando: {repo_name} ({language})")
    
    try:
        Repo.clone_from(repo_url, temp_dir, depth=1)
        
        repo_words = []
        for root, dirs, files in os.walk(temp_dir):
            for file in files:
                filepath = os.path.join(root, file)
                if language == 'Python' and file.endswith('.py'):
                    repo_words.extend(extract_python_words(filepath))
                elif language == 'Java' and file.endswith('.java'):
                    repo_words.extend(extract_java_words(filepath))
        
        if repo_words:
            payload = {
                'repo': repo_name,
                'language': language,
                'words': repo_words
            }
            requests.post(f"{VISUALIZER_URL}/api/data", json=payload)
            print(f"-> Enviadas {len(repo_words)} palabras de {repo_name}")
            
    except Exception as e:
        print(f"Error procesando {repo_name}: {e}")
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)

def main():
    print("Miner iniciado. Esperando orden del Visualizer para comenzar...")
    languages = ['Python', 'Java']
    
    while True:
        if should_miner_run():
            for lang in languages:
                
                if not should_miner_run(): 
                    break
                    
                repos = get_top_repositories(lang, limit=3)
                for repo in repos:
                    if not should_miner_run():
                        break
                    process_repository(repo, lang)
            
            print("Ciclo completado. Pausa de 30 segundos...")
            time.sleep(30)
        else:
            time.sleep(3)

if __name__ == "__main__":
    main()
