import argparse
import requests

# Configurações do seu Nexus
BASE_URL = "https://nexus.matera.com:8443/service/rest/v1/search"
USERNAME = ""
PASSWORD = ""

def listar_versoes(lista_libs):
    auth = (USERNAME, PASSWORD) if USERNAME and PASSWORD else None

    for lib in lista_libs:
        lib = lib.strip()
        if not lib:
            continue

        partes = lib.split(':')
        
        # Validação estrita para 2 partes
        if len(partes) != 2:
            print(f"\n❌ [{lib}] FORMATO INVÁLIDO. Esperado: groupId:artifactId")
            continue
            
        group_id, artifact_id = partes
        
        versoes_encontradas = set()
        continuation_token = None
        pagina = 1
        
        print(f"\n🔎 Buscando versões para: {lib}...")
        
        try:
            while True:
                # Mantendo a otimização de performance (filtro POM e s/ classificador)
                params = {
                    'maven.groupId': group_id,
                    'maven.artifactId': artifact_id,
                    'maven.extension': 'pom',
                    'maven.classifier': ''
                }
                
                if continuation_token:
                    params['continuationToken'] = continuation_token
                
                # Mude verify=True para False se tiver erro de SSL
                response = requests.get(BASE_URL, params=params, auth=auth, verify=True, timeout=30)
                response.raise_for_status()
                
                data = response.json()
                itens = data.get('items', [])
                
                if not itens:
                    break
                
                for item in itens:
                    versao = item.get('version')
                    if versao:
                        versoes_encontradas.add(versao)
                
                continuation_token = data.get('continuationToken')
                if not continuation_token:
                    break 
                    
                pagina += 1
            
            # Limpa a linha de feedback
            print("                                                  ", end='\r')
            
            if not versoes_encontradas:
                print("   -> Nenhuma versão encontrada no Nexus.")
            else:
                versoes_ordenadas = sorted(list(versoes_encontradas), reverse=True)
                
                print(f"   ✅ {len(versoes_ordenadas)} versão(ões) encontrada(s):")
                for v in versoes_ordenadas:
                    print(f"      - {v}")
                
        except requests.exceptions.Timeout:
            print(f"\n   -> ⚠️ ERRO: Tempo limite de conexão excedido (Timeout).")
        except requests.exceptions.RequestException as e:
            print(f"\n   -> ⚠️ ERRO DE CONEXÃO: {e}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Lista todas as versões disponíveis de uma biblioteca no Nexus.")
    parser.add_argument('libs', nargs='+', help="Lista de libs no formato groupId:artifactId")

    args = parser.parse_args()
    listar_versoes(args.libs)