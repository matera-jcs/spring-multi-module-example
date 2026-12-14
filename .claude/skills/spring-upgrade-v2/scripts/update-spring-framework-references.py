import os
import shutil
import subprocess


def _cleanup(pasta_temp):
    """Remove a pasta temporária, se existir."""
    try:
        if os.path.exists(pasta_temp):
            shutil.rmtree(pasta_temp)
            print(f"🧹 Pasta temporária '{os.path.basename(pasta_temp)}' limpa!")
    except Exception as e:
        print(f"⚠️ Aviso ao limpar a pasta temporária: {e}")


def atualizar_spring_framework_references():
    """
    Clona a Wiki do Spring Framework via Git e copia os arquivos .md relevantes para a pasta de referências.
    """
    print("\n--- [2] Atualizando Release Notes e Upgrading Guides ---")
    
    # Configuração de diretórios
    pasta_do_script = os.path.dirname(os.path.abspath(__file__))
    pasta_raiz = os.path.dirname(pasta_do_script)
    pasta_destino = os.path.join(pasta_raiz, "references/springframework")
    pasta_temp = os.path.join(pasta_do_script, ".temp-spring-framework")
    pasta_wiki = os.path.join(pasta_temp, "wiki")
    
    # Limpa pasta temporária antes do processamento (se existir)
    if os.path.exists(pasta_temp):
        shutil.rmtree(pasta_temp)
        print("🧹 Pasta temporária '.temp-spring-framework' limpa antes do processamento.")
    
    # Prepara os diretórios
    os.makedirs(pasta_destino, exist_ok=True)
    os.makedirs(pasta_temp, exist_ok=True)
    
    try:
        # Clona a Wiki
        url_repositorio_wiki = "https://github.com/spring-projects/spring-framework.wiki.git"
        subprocess.run(
            ["git", "clone", "--depth", "1", url_repositorio_wiki, pasta_wiki], 
            check=True, 
            capture_output=True
        )
        print("✅ Repositório da Wiki clonado com sucesso para a pasta temporária.")

        # Varre o diretório raiz da wiki e copia os arquivos .md relevantes
        # Arquivos relevantes: nome termina com "Release-Notes" ou inicia com "Upgrading-to-Spring-Framework"
        import re
        padrao_release_notes = re.compile(r".*Release-Notes\.md$")
        padrao_upgrading = re.compile(r"^Upgrading-to-Spring-Framework.*\.md$")
        arquivos_copiados = 0
        
        for arquivo in os.listdir(pasta_wiki):
            if arquivo.endswith(".md") and (padrao_release_notes.match(arquivo) or padrao_upgrading.match(arquivo)):
                caminho_origem = os.path.join(pasta_wiki, arquivo)
                caminho_dest = os.path.join(pasta_destino, arquivo)
                
                shutil.copy(caminho_origem, caminho_dest)
                arquivos_copiados += 1
                    
        print(f"✅ {arquivos_copiados} arquivos '.md' copiados para a pasta /references.")
    except subprocess.CalledProcessError as e:
        print(f"❌ Erro ao executar o git clone: {e.stderr.decode('utf-8')}")
    except FileNotFoundError:
        print(f"❌ Erro: O comando 'git' não foi encontrado no sistema.")
    finally:
        # Sempre limpa a pasta temporária
        _cleanup(pasta_temp)


if __name__ == "__main__":
    # Execução sequencial dos dois métodos
    atualizar_spring_framework_references()
    print("\n🚀 Script finalizado com sucesso! A base da Copilot Skill está atualizada.")
