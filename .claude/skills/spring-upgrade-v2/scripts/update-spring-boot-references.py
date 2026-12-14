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


def atualizar_spring_boot_references():
    """
    Clona a Wiki do Spring Boot via Git e copia os arquivos .asciidoc para a pasta de referências.
    """
    print("\n--- [2] Atualizando Release Notes e Migration Guides ---")
    
    # Configuração de diretórios
    pasta_do_script = os.path.dirname(os.path.abspath(__file__))
    pasta_raiz = os.path.dirname(pasta_do_script)
    pasta_destino = os.path.join(pasta_raiz, "references/springboot")
    pasta_temp = os.path.join(pasta_do_script, ".temp-spring-boot")
    pasta_wiki = os.path.join(pasta_temp, "wiki")
    
    # Limpa pasta temporária antes do processamento (se existir)
    if os.path.exists(pasta_temp):
        shutil.rmtree(pasta_temp)
        print("🧹 Pasta temporária '.temp-spring-boot' limpa antes do processamento.")
    
    # Prepara os diretórios
    os.makedirs(pasta_destino, exist_ok=True)
    os.makedirs(pasta_temp, exist_ok=True)
    
    try:
        # Clona a Wiki
        url_repositorio_wiki = "https://github.com/spring-projects/spring-boot.wiki.git"
        subprocess.run(
            ["git", "clone", "--depth", "1", url_repositorio_wiki, pasta_wiki], 
            check=True, 
            capture_output=True
        )
        print("✅ Repositório da Wiki clonado com sucesso para a pasta temporária.")

        # Varre a pasta ./releasenotes e copia os arquivos alvo
        pasta_releasenotes = os.path.join(pasta_wiki, "releasenotes")
        
        if os.path.exists(pasta_releasenotes):
            import re
            padrao = re.compile(r"^Spring-Boot-.+-(Migration-Guide|Release-Notes)\.asciidoc$")
            arquivos_copiados = 0
            for arquivo in os.listdir(pasta_releasenotes):
                if padrao.match(arquivo):
                    caminho_origem = os.path.join(pasta_releasenotes, arquivo)
                    caminho_dest = os.path.join(pasta_destino, arquivo)
                    
                    shutil.copy(caminho_origem, caminho_dest)
                    arquivos_copiados += 1
                    
            print(f"✅ {arquivos_copiados} arquivos '.asciidoc' copiados para a pasta /references.")
        else:
            print("❌ Erro: A pasta 'releasenotes' não foi encontrada dentro do repositório clonado.")
    except subprocess.CalledProcessError as e:
        print(f"❌ Erro ao executar o git clone: {e.stderr.decode('utf-8')}")
    except FileNotFoundError:
        print(f"❌ Erro: O comando 'git' não foi encontrado no sistema.")
    finally:
        # Sempre limpa a pasta temporária
        _cleanup(pasta_temp)


if __name__ == "__main__":
    # Execução sequencial dos dois métodos
    atualizar_spring_boot_references()
    print("\n🚀 Script finalizado com sucesso! A base da Copilot Skill está atualizada.")
