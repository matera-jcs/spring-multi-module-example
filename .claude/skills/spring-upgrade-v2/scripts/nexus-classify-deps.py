import argparse
import requests

# Configurações do seu Nexus
BASE_URL = "https://nexus.matera.com:8443/service/rest/v1/search"
USERNAME = ""
PASSWORD = ""

# Lista de repositórios que definem uma biblioteca como interna
REPOSITORIOS_INTERNOS = {"releases", "snapshots", "matera-snapshot"}

def classificar_libs(lista_libs):
    auth = (USERNAME, PASSWORD) if USERNAME and PASSWORD else None

    for lib in lista_libs:
        lib = lib.strip()
        if not lib:
            continue

        partes = lib.split(':')
        
        if len(partes) != 3:
            print(f"{lib} -> FORMATO INVÁLIDO")
            continue
            
        # FAST-PATH: Se a string contiver "matera" (ignorando maiúsculas/minúsculas), 
        # já classifica como INTERNA e pula a requisição ao Nexus
        if "matera" in lib.lower():
            print(f"{lib} -> INTERNA")
            continue
            
        group_id, artifact_id, version = partes
        
        params = {
            'maven.groupId': group_id,
            'maven.artifactId': artifact_id,
            'maven.baseVersion': version
        }
        
        try:
            # Mude verify=True para False se tiver erro de SSL auto-assinado
            response = requests.get(BASE_URL, params=params, auth=auth, verify=True, timeout=30)
            response.raise_for_status()
            
            data = response.json()
            itens = data.get('items', [])
            
            if not itens:
                print(f"{lib} -> NÃO ENCONTRADA NO NEXUS")
                continue
            
            # Extrai todos os repositórios onde a lib foi encontrada
            repos_encontrados = {item.get('repository') for item in itens}
            
            # Se houver interseção entre os repositórios encontrados e a lista de internos
            if repos_encontrados.intersection(REPOSITORIOS_INTERNOS):
                tipo = "INTERNA"
            else:
                tipo = "EXTERNA"
                
            print(f"{lib} -> {tipo}")
            
        except requests.exceptions.RequestException:
            print(f"{lib} -> ERRO DE CONEXÃO")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Classifica bibliotecas do Nexus como Internas ou Externas.")
    parser.add_argument('libs', nargs='+', help="Lista de libs (ex: groupId:artifactId:version)")

    args = parser.parse_args()
    classificar_libs(args.libs)