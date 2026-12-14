import os
import requests
import re
from datetime import datetime


def gerar_tabela_unificada():
    """
    Consulta a API do endoflife.date e o Maven Central para gerar uma tabela unificada
    com Spring Boot e Spring Framework.
    """
    print("\n--- [1] Consultando API do endoflife.date ---")
    url_api = "https://endoflife.date/api/v1/products/spring-boot/"
    
    try:
        resposta = requests.get(url_api, timeout=30)
        resposta.raise_for_status()
        dados = resposta.json()
    except requests.RequestException as e:
        print(f"❌ Erro ao consultar a API: {e}")
        return

    releases = dados.get("result", {}).get("releases", [])
    if not releases:
        print("⚠️ Aviso: Nenhuma versão encontrada no JSON.")
        return

    hoje = datetime.now().date()
    data_atual = hoje.strftime("%d/%m/%Y")
    
    # Configuração de diretórios
    pasta_do_script = os.path.dirname(os.path.abspath(__file__))
    pasta_raiz = os.path.dirname(pasta_do_script)
    pasta_destino = os.path.join(pasta_raiz, "references")
    os.makedirs(pasta_destino, exist_ok=True)
    
    caminho_referencia_md = os.path.join(pasta_destino, "spring-compatibility.md")
    
    print(f"📋 Processando {len(releases)} versões do Spring Boot...")
    
    # Lista para armazenar dados unificados
    dados_unificados = []
    
    for release in releases:
        versao_sb = release.get("name")
        latest_sb = release.get("latest", {}).get("name", "Desconhecido")
        custom_data = release.get("custom", {})
        java_versions = custom_data.get("supportedJavaVersions", "Não informado")
        
        # Buscar Spring Framework no Maven Central
        spring_framework_version = "Não encontrado"
        
        # URL para buscar o pom.xml do spring-boot-dependencies no Maven Central
        # Versões até 2.3 usam formato "2.3.0.RELEASE", versões mais novas usam "3.2.0"
        partes = versao_sb.split('.')
        major = int(partes[0])
        minor = int(partes[1]) if len(partes) > 1 else 0
        
        if major < 2 or (major == 2 and minor <= 3):
            versao_url = f"{versao_sb}.0.RELEASE"
        else:
            versao_url = f"{versao_sb}.0"
        
        url_pom = f"https://repo1.maven.org/maven2/org/springframework/boot/spring-boot-dependencies/{versao_url}/spring-boot-dependencies-{versao_url}.pom"
        
        try:
            resposta_pom = requests.get(url_pom, timeout=30)
            if resposta_pom.status_code == 200:
                # Usa regex para extrair a versão do Spring Framework
                match = re.search(r'<spring-framework\.version>([^<]+)</spring-framework\.version>', resposta_pom.text)
                
                if match:
                    spring_framework_version = match.group(1).strip()
                    # Se o valor for uma referência ${...}, resolve para o valor real
                    if spring_framework_version.startswith('${') and spring_framework_version.endswith('}'):
                        prop_referenciada = spring_framework_version[2:-1]
                        match_referencia = re.search(rf'<{re.escape(prop_referenciada)}>([^<]+)</{re.escape(prop_referenciada)}>', resposta_pom.text)
                        if match_referencia:
                            spring_framework_version = match_referencia.group(1).strip()
                else:
                    # Tenta com spring.version (versões muito antigas)
                    match = re.search(r'<spring\.version>([^<]+)</spring\.version>', resposta_pom.text)
                    if match:
                        spring_framework_version = match.group(1).strip()
                
                if spring_framework_version:
                    # Extrair apenas major.minor da versão do Spring Framework (ex: 6.1.1 → 6.1)
                    partes_sf = spring_framework_version.split('.')
                    versao_sf_curta = f"{partes_sf[0]}.{partes_sf[1]}" if len(partes_sf) >= 2 else spring_framework_version
                    
                    dados_unificados.append({
                        'versao_sb': versao_sb,
                        'latest_sb': latest_sb,
                        'versao_sf_line': versao_sf_curta,
                        'versao_sf_patch': spring_framework_version,
                        'java_versions': java_versions
                    })
                    
                    print(f"  ✅ {versao_sb}.x → Spring Framework {versao_sf_curta}.x (patch: {spring_framework_version})")
        except requests.RequestException as e:
            print(f"    ⚠️ Erro ao buscar Spring Framework para {versao_sb}: {e}")
    
    # Gerar tabela unificada
    with open(caminho_referencia_md, "w", encoding="utf-8") as f:
        f.write("# Compatibilidade Spring Boot → Spring Framework \n")
        f.write(f"> **Fonte Spring Boot:** {url_api} \\\n")
        f.write("> **Fonte Spring Framework:** Maven Central \\\n")
        f.write(f"> **Última atualização:** {data_atual}")
        f.write("\n\n---\n\n")
        
        f.write("| Spring Boot Line | SB Last Patch | Spring Framework Line | SF Last Patch | Java Supported |\n")
        f.write("| ---------------- | ------------- | --------------------- | ------------- | -------------- |\n")
        
        for dado in sorted(dados_unificados, key=lambda x: tuple(map(int, x['versao_sb'].split('.'))), reverse=True):
            f.write(f"| **{dado['versao_sb']}.x** | `{dado['latest_sb']}` | **{dado['versao_sf_line']}.x** | `{dado['versao_sf_patch']}` | Java {dado['java_versions']} |\n")
    
    print(f"\n✅ Tabela unificada gerada em: {caminho_referencia_md}")


if __name__ == "__main__":
    # Executar a tabela unificada
    gerar_tabela_unificada()
    print("\n🚀 Script finalizado com sucesso! A base da Copilot Skill está atualizada.")