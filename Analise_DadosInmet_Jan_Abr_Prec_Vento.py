import os
import pandas as pd
import glob
from datetime import datetime

# Diretório onde estão os arquivos CSV
diretorio = r'C:\Users\andre\Desktop\$2a$10$R3JYOJ5Eb8pRi0JmTGGZaug4am2cqhTqmEpvLhgU8PCwI9MyZyC1q'

# Lista para armazenar os resultados
resultados = []

# Dicionário para mapear códigos de estações para nomes de cidades
mapa_estacoes_cidades = {}

# Dicionário para armazenar coordenadas de estações
mapa_estacoes_coordenadas = {}

# Definir limites para considerar "altos" valores
LIMITE_PRECIPITACAO = 20.0  # mm (ajuste conforme necessário)
LIMITE_RAJADA = 10.0       # m/s (ajuste conforme necessário)

# Função para extrair o nome da estação do arquivo
def extrair_estacao(caminho_arquivo):
    nome_arquivo = os.path.basename(caminho_arquivo)
    # Formato esperado: dados_XXXX_D_20250101_20250401.csv ou dados_XXXX_D_2025-01-01_2025-04-01.csv
    partes = nome_arquivo.split('_')
    if len(partes) >= 2:
        return partes[1]  # Retorna o código da estação (XXXX)
    return "Desconhecida"

# Função para extrair informações da estação do arquivo (incluindo latitude e longitude)
def extrair_informacoes_estacao(caminho_arquivo):
    estacao = extrair_estacao(caminho_arquivo)
    cidade = "Desconhecida"  # Valor padrão
    latitude = None
    longitude = None
    
    # Tenta extrair o nome da cidade, latitude e longitude das primeiras linhas do arquivo
    try:
        with open(caminho_arquivo, 'r', encoding='utf-8', errors='ignore') as file:
            # Lê as primeiras 10 linhas (ou menos se o arquivo for menor)
            primeiras_linhas = []
            for _ in range(10):
                try:
                    linha = next(file)
                    primeiras_linhas.append(linha)
                except StopIteration:
                    break
            
            # A primeira linha (célula A1) geralmente contém o nome da cidade no formato "Nome: CIDADE"
            if primeiras_linhas and len(primeiras_linhas) > 0:
                primeira_linha = primeiras_linhas[0].strip()
                if primeira_linha.startswith("Nome:"):
                    # Extrai o nome da cidade depois de "Nome:"
                    cidade = primeira_linha.split(':', 1)[1].strip()
                    print(f"Nome da cidade extraído: {cidade}")
            
            # Procura por latitude (célula A3) e longitude (célula A4) nas primeiras linhas
            for i, linha in enumerate(primeiras_linhas):
                linha_strip = linha.strip()
                
                # Se não encontrou o nome da cidade na primeira linha, continua procurando
                if cidade == "Desconhecida" and linha_strip.startswith("Nome:"):
                    cidade = linha_strip.split(':', 1)[1].strip()
                    print(f"Nome da cidade encontrado em outra linha: {cidade}")
                
                # Extrai a latitude (geralmente na linha 3)
                if linha_strip.startswith("Latitude:"):
                    try:
                        latitude = float(linha_strip.split(':', 1)[1].strip())
                        print(f"Latitude extraída: {latitude}")
                    except (ValueError, IndexError):
                        print(f"Erro ao extrair latitude da linha: {linha_strip}")
                
                # Extrai a longitude (geralmente na linha 4)
                if linha_strip.startswith("Longitude:"):
                    try:
                        longitude = float(linha_strip.split(':', 1)[1].strip())
                        print(f"Longitude extraída: {longitude}")
                    except (ValueError, IndexError):
                        print(f"Erro ao extrair longitude da linha: {linha_strip}")
    except Exception as e:
        print(f"Erro ao extrair informações da estação {estacao}: {str(e)}")
    
    # Armazena o mapeamento no dicionário global
    mapa_estacoes_cidades[estacao] = cidade
    
    # Armazena as coordenadas no dicionário global
    if latitude is not None and longitude is not None:
        mapa_estacoes_coordenadas[estacao] = {'latitude': latitude, 'longitude': longitude}
    
    return estacao, cidade, latitude, longitude

# Caso não consiga encontrar cidades nos arquivos, usar um mapeamento predefinido
def carregar_mapeamento_cidades():
    # Dicionário manual de mapeamento estação -> cidade
    # Você pode preencher manualmente este dicionário se tiver as informações
    mapeamento_manual = {
        # Alguns exemplos (substitua pelos dados reais se disponíveis)
        'A001': 'São Paulo',
        'A002': 'Rio de Janeiro',
        'A003': 'Belo Horizonte',
        # ... adicione mais mapeamentos conforme necessário
    }
    
    # Tentar carregar de um arquivo se existir
    arquivo_mapeamento = os.path.join(os.path.dirname(diretorio), "mapeamento_estacoes_cidades.csv")
    if os.path.exists(arquivo_mapeamento):
        try:
            df_mapeamento = pd.read_csv(arquivo_mapeamento)
            # Assumindo que o arquivo tem colunas 'Estacao' e 'Cidade'
            for _, row in df_mapeamento.iterrows():
                mapeamento_manual[row['Estacao']] = row['Cidade']
            print(f"Mapeamento de cidades carregado do arquivo: {arquivo_mapeamento}")
        except Exception as e:
            print(f"Erro ao carregar mapeamento de cidades: {str(e)}")
    
    return mapeamento_manual

# Função para processar cada arquivo
def processar_arquivo(caminho_arquivo):
    try:
        # Extrair o nome da estação, cidade e coordenadas do arquivo
        estacao, cidade, latitude, longitude = extrair_informacoes_estacao(caminho_arquivo)
        nome_arquivo = os.path.basename(caminho_arquivo)
        
        # Lendo o arquivo linha por linha para pular o cabeçalho não-padrão
        with open(caminho_arquivo, 'r', encoding='utf-8', errors='ignore') as file:
            linhas = file.readlines()
        
        # Imprime as primeiras linhas para debug (apenas para o primeiro arquivo)
        if estacao == 'A001':
            print("\nPrimeiras 15 linhas do arquivo A001:")
            for i, linha in enumerate(linhas[:15]):
                print(f"Linha {i+1}: {linha.strip()}")
                
        # Identificando onde começa a tabela real de dados (após os metadados)
        indice_inicio = 0
        for i, linha in enumerate(linhas):
            # Verificamos todas as possíveis variações do cabeçalho
            if ("Data;" in linha and 
                ("Precipitacao" in linha or "Precipitação" in linha) and 
                ("Rajada" in linha or "Vento" in linha)):
                indice_inicio = i
                print(f"Cabeçalho encontrado na linha {i+1}: {linha.strip()}")
                break
        
        # Se não encontrou o cabeçalho padrão, tenta alternativas mais flexíveis
        if indice_inicio == 0:
            for i, linha in enumerate(linhas):
                # Procura por linhas que têm 'Data' como primeiro campo e pelo menos 3 campos no total
                campos = linha.split(';')
                if (len(campos) >= 3 and 
                    ('Data' in campos[0] or 'data' in campos[0] or 'DATE' in campos[0])):
                    indice_inicio = i
                    print(f"Cabeçalho alternativo encontrado na linha {i+1}: {linha.strip()}")
                    break
        
        # Se ainda não encontrou, procura pela primeira linha que tenha o formato de data esperado
        if indice_inicio == 0:
            import re
            padrao_data = re.compile(r'\d{2}/\d{2}/\d{4}')
            for i, linha in enumerate(linhas):
                if padrao_data.match(linha.split(';')[0].strip()):
                    # Se encontrou uma linha começando com data, o cabeçalho é a linha anterior
                    indice_inicio = max(0, i-1)
                    print(f"Linha com data encontrada, usando linha {indice_inicio+1} como cabeçalho")
                    break
        
        # Verificando se encontramos um cabeçalho válido
        if indice_inicio == 0:
            print(f"ALERTA: Não foi possível identificar um cabeçalho válido no arquivo {nome_arquivo}")
            
            # Como último recurso, verifica se o arquivo tem alguma linha com 5 campos
            # (assumindo que o formato esperado tem 5 colunas)
            for i, linha in enumerate(linhas):
                campos = linha.split(';')
                if len(campos) >= 5:
                    indice_inicio = i
                    print(f"Usando linha {i+1} com {len(campos)} campos como cabeçalho")
                    break
            
            if indice_inicio == 0:
                print(f"Não foi possível processar o arquivo {nome_arquivo}. Formato não reconhecido.")
                return
        
        # Extraindo apenas as linhas relevantes (cabeçalho + dados)
        linhas_relevantes = linhas[indice_inicio:]
        
        print(f"Processando {len(linhas_relevantes)} linhas de dados incluindo cabeçalho")
        
        # Criando um arquivo temporário com apenas as linhas relevantes
        import tempfile
        temp_file = tempfile.NamedTemporaryFile(delete=False, mode='w', encoding='utf-8', suffix='.csv')
        temp_file.writelines(linhas_relevantes)
        temp_file_path = temp_file.name
        temp_file.close()
        
        try:
            # Lendo o arquivo temporário como CSV
            df = pd.read_csv(temp_file_path, sep=';', decimal=',', on_bad_lines='skip', 
                            encoding='utf-8', low_memory=False)
            
            # Exibindo as primeiras linhas para debug (apenas para o primeiro arquivo)
            if estacao == 'A001':
                print("\nPrimeiras linhas do DataFrame após processamento:")
                print(df.head())
                print("\nColunas identificadas:", df.columns.tolist())
        except Exception as e:
            print(f"Erro ao ler o arquivo CSV após extração do cabeçalho: {str(e)}")
            
            # Tentativa alternativa: ler linha por linha e construir o DataFrame manualmente
            try:
                print("Tentando método alternativo de leitura...")
                cabecalho = linhas_relevantes[0].strip().split(';')
                dados = []
                for linha in linhas_relevantes[1:]:
                    valores = linha.strip().split(';')
                    if len(valores) == len(cabecalho):
                        dados.append(valores)
                
                df = pd.DataFrame(dados, columns=cabecalho)
                print(f"Método alternativo: criado DataFrame com {len(df)} linhas e {len(df.columns)} colunas")
            except Exception as e2:
                print(f"Método alternativo falhou: {str(e2)}")
                
                # Limpando o arquivo temporário antes de sair
                try:
                    os.unlink(temp_file_path)
                except:
                    pass
                    
                return
        
        # Limpando o arquivo temporário
        try:
            os.unlink(temp_file_path)
        except:
            print(f"Aviso: Não foi possível remover o arquivo temporário {temp_file_path}")
        
        # Renomeando colunas: primeiro procuramos quais colunas contêm as informações que precisamos
        colunas_data = []
        colunas_precipitacao = []
        colunas_rajada = []
        
        for coluna in df.columns:
            col_lower = coluna.lower()
            
            # Identificar coluna de data - verifica variações específicas incluindo "medicao"
            if 'data medicao' in col_lower or 'data med' in col_lower or 'data' in col_lower or 'date' in col_lower or 'dia' in col_lower:
                colunas_data.append(coluna)
                
            # Identificar coluna de precipitação - inclui frases específicas dos seus arquivos
            if ('precip' in col_lower or 'chuva' in col_lower or 'pluvio' in col_lower or 
                'pluv' in col_lower or 'mm' in col_lower or 'total, diario' in col_lower):
                colunas_precipitacao.append(coluna)
                
            # Identificar coluna de rajada de vento - inclui frases específicas dos seus arquivos
            if ('rajada' in col_lower or 'vento' in col_lower or 'm/s' in col_lower or 
                'wind' in col_lower or 'gust' in col_lower or 'maxima diaria' in col_lower):
                colunas_rajada.append(coluna)
        
        # Debug: mostrar colunas identificadas (apenas para os primeiros arquivos)
        if estacao in ['A001', 'A002', 'A003']:
            print(f"Colunas identificadas em {nome_arquivo}:")
            print(f"  Data: {colunas_data}")
            print(f"  Precipitação: {colunas_precipitacao}")
            print(f"  Rajada: {colunas_rajada}")
        
        # Selecionar as colunas corretas se identificamos mais de uma possibilidade
        coluna_data = colunas_data[0] if colunas_data else None
        coluna_precipitacao = colunas_precipitacao[0] if colunas_precipitacao else None
        coluna_rajada = colunas_rajada[0] if colunas_rajada else None
        
        # Se não conseguimos identificar todas as colunas necessárias
        if not (coluna_data and coluna_precipitacao and coluna_rajada):
            # Se tiver exatamente 4 colunas, podemos tentar usar posições padrão conforme o formato identificado
            if len(df.columns) >= 4:
                print(f"Tentando usar posições padrão para as colunas em {nome_arquivo}")
                if not coluna_data:
                    coluna_data = df.columns[0]  # A primeira coluna é geralmente a data
                if not coluna_precipitacao:
                    coluna_precipitacao = df.columns[1]  # A segunda coluna é geralmente precipitação
                if not coluna_rajada:
                    coluna_rajada = df.columns[3]  # A quarta coluna é geralmente rajada
            else:
                print(f"Arquivo {nome_arquivo} não contém todas as colunas necessárias.")
                print(f"Colunas disponíveis: {df.columns.tolist()}")
                print(f"Colunas identificadas - Data: {coluna_data}, Precipitação: {coluna_precipitacao}, Rajada: {coluna_rajada}")
                return
        
        # Renomear as colunas para padronizar
        renames = {}
        if coluna_data and coluna_data != 'Data':
            renames[coluna_data] = 'Data'
        if coluna_precipitacao and coluna_precipitacao != 'Precipitacao':
            renames[coluna_precipitacao] = 'Precipitacao'
        if coluna_rajada and coluna_rajada != 'Rajada':
            renames[coluna_rajada] = 'Rajada'
            
        if renames:
            df = df.rename(columns=renames)
        
        # Verificar se as colunas necessárias existem após o renomeamento
        if 'Precipitacao' not in df.columns or 'Rajada' not in df.columns or 'Data' not in df.columns:
            print(f"Colunas necessárias ainda não estão disponíveis após renomeamento em {nome_arquivo}")
            print(f"Colunas disponíveis: {df.columns.tolist()}")
            return
            
        # Verificar valores nas primeiras linhas (apenas para debug nos primeiros arquivos)
        if estacao in ['A001', 'A002', 'A003']:
            print(f"Primeiras 2 linhas após renomeamento:")
            print(df.head(2).to_string())
            
        # Converter dados de string para numérico
        df['Precipitacao'] = pd.to_numeric(df['Precipitacao'], errors='coerce')
        df['Rajada'] = pd.to_numeric(df['Rajada'], errors='coerce')
        
        # Se a coluna de data estiver vazia ou todos os valores forem NaT após a conversão, 
        # vamos criar uma sequência artificial de datas no período solicitado
        try:
            # Primeiro tenta o formato padrão DD/MM/YYYY
            df['Data'] = pd.to_datetime(df['Data'], errors='coerce', dayfirst=True)
            
            # Verificar se a conversão de data funcionou
            if df['Data'].isna().all():
                print(f"Não foi possível converter a coluna de data para {nome_arquivo}. Criando sequência de datas artificiais.")
                # Criar sequência de datas de 01/01/2025 a 01/04/2025
                data_inicio = datetime(2025, 1, 1)
                data_fim = datetime(2025, 4, 1)
                dias = (data_fim - data_inicio).days + 1
                
                # Se o DataFrame tem menos linhas que o período, ajustar
                if len(df) < dias:
                    print(f"Aviso: DataFrame tem apenas {len(df)} linhas, mas o período tem {dias} dias.")
                    datas = pd.date_range(start=data_inicio, periods=len(df))
                else:
                    datas = pd.date_range(start=data_inicio, end=data_fim)
                    # Se o DataFrame tem mais linhas que o período, cortar
                    if len(df) > len(datas):
                        df = df.iloc[:len(datas)]
                
                df['Data'] = datas[:len(df)]
        except Exception as e:
            print(f"Erro ao processar datas para {nome_arquivo}: {str(e)}")
            # Tentar criar datas artificiais como último recurso
            data_inicio = datetime(2025, 1, 1)
            datas = pd.date_range(start=data_inicio, periods=len(df))
            df['Data'] = datas
        
        # Se a data depois da conversão ainda estiver inválida, filtrar com as datas criadas artificialmente
        if df['Data'].isna().all() or len(df[df['Data'].notna()]) == 0:
            print(f"Aviso: Todas as datas são inválidas em {nome_arquivo}. Usando sequência artificial de datas.")
            data_inicio = datetime(2025, 1, 1)
            datas = pd.date_range(start=data_inicio, periods=len(df))
            df['Data'] = datas
        
        # Filtrar apenas dados do período desejado
        inicio = datetime(2025, 1, 1)
        fim = datetime(2025, 4, 1)
        df = df[(df['Data'] >= inicio) & (df['Data'] <= fim)]
        
        # Verificar se temos dados válidos após a filtragem
        if df.empty:
            print(f"Sem dados válidos para {nome_arquivo} após filtragem de datas.")
            return
        
        # Verificar se temos dados de precipitação e rajada para processamento
        if df['Precipitacao'].isna().all() or df['Rajada'].isna().all():
            print(f"Sem dados válidos de precipitação ou rajada para {nome_arquivo}.")
            return
        
        # Filtrar linhas com valores válidos para as colunas que nos interessam
        df_validos = df.dropna(subset=['Precipitacao', 'Rajada'])
        
        if df_validos.empty:
            print(f"Arquivo {nome_arquivo} não contém dados válidos após filtragem.")
            return
            
        # Filtrar os eventos com alta precipitação E altas rajadas de vento
        eventos_extremos = df_validos[(df_validos['Precipitacao'] >= LIMITE_PRECIPITACAO) & 
                                    (df_validos['Rajada'] >= LIMITE_RAJADA)]
        
        # Se houver eventos extremos, registrar os valores máximos
        if not eventos_extremos.empty:
            precipitacao_max = eventos_extremos['Precipitacao'].max()
            rajada_max = eventos_extremos['Rajada'].max()
            
            # Encontra a data do evento com precipitação máxima
            idx_max_precip = eventos_extremos['Precipitacao'].idxmax()
            if idx_max_precip is not None and idx_max_precip in eventos_extremos.index:
                data_evento = eventos_extremos.loc[idx_max_precip, 'Data']
            else:
                data_evento = eventos_extremos['Data'].iloc[0]
            
            resultados.append({
                'Estacao': estacao,
                'Cidade': cidade,
                'Latitude': latitude,
                'Longitude': longitude,
                'Data': data_evento,
                'Precipitacao_Max': precipitacao_max,
                'Rajada_Max': rajada_max,
                'Eventos_Extremos': len(eventos_extremos)
            })
            
            print(f"Arquivo {nome_arquivo} processado: {len(eventos_extremos)} eventos extremos encontrados.")
        else:
            print(f"Arquivo {nome_arquivo} processado: nenhum evento extremo encontrado.")
            
    except Exception as e:
        print(f"Erro ao processar o arquivo {caminho_arquivo}: {str(e)}")

# Processar todos os arquivos CSV no diretório
def processar_diretorio():
    padrao_arquivos = os.path.join(diretorio, "*.csv")
    arquivos = glob.glob(padrao_arquivos)
    
    total_arquivos = len(arquivos)
    print(f"Total de {total_arquivos} arquivos encontrados para análise.")
    
    for i, arquivo in enumerate(arquivos):
        print(f"Processando arquivo {i+1} de {total_arquivos}: {arquivo}")
        processar_arquivo(arquivo)

# Gerar tabela final com os resultados
def gerar_tabela_resultados():
    if not resultados:
        print("Nenhum resultado encontrado nos arquivos analisados.")
        return
    
    # Criar DataFrame com os resultados
    df_resultados = pd.DataFrame(resultados)
    
    # Ordenar por precipitação (do maior para o menor)
    df_resultados = df_resultados.sort_values(by=['Precipitacao_Max', 'Rajada_Max'], ascending=False)
    
    # Formatar a data para melhor legibilidade
    df_resultados['Data'] = df_resultados['Data'].dt.strftime('%d/%m/%Y')
    
    # Salvar mapeamento de estações e cidades para uso futuro
    try:
        # Criar DataFrame com estações, cidades e coordenadas
        mapeamento_dados = []
        for estacao in mapa_estacoes_cidades:
            cidade = mapa_estacoes_cidades.get(estacao, "Desconhecida")
            coordenadas = mapa_estacoes_coordenadas.get(estacao, {'latitude': None, 'longitude': None})
            
            mapeamento_dados.append({
                'Estacao': estacao,
                'Cidade': cidade,
                'Latitude': coordenadas['latitude'],
                'Longitude': coordenadas['longitude']
            })
        
        df_mapeamento = pd.DataFrame(mapeamento_dados)
        caminho_mapeamento = os.path.join(os.path.dirname(diretorio), "mapeamento_estacoes_info.csv")
        df_mapeamento.to_csv(caminho_mapeamento, index=False)
        print(f"Mapeamento de estações, cidades e coordenadas salvo em: {caminho_mapeamento}")
    except Exception as e:
        print(f"Erro ao salvar mapeamento: {str(e)}")
    
    # Salvar resultados em um novo arquivo CSV
    caminho_saida = os.path.join(os.path.dirname(diretorio), "resultados_eventos_extremos.csv")
    df_resultados.to_csv(caminho_saida, index=False)
    
    # Também salvar como Excel para melhor visualização
    caminho_excel = os.path.join(os.path.dirname(diretorio), "resultados_eventos_extremos.xlsx")
    try:
        df_resultados.to_excel(caminho_excel, index=False)
        print(f"- Excel: {caminho_excel}")
    except Exception as e:
        print(f"Não foi possível salvar o arquivo Excel: {str(e)}")
    
    print(f"\nAnálise concluída! Resultados salvos em:")
    print(f"- CSV: {caminho_saida}")
    
    # Mostrar as 10 estações com os maiores valores
    print("\nTop 10 estações com maiores eventos de precipitação e rajadas:")
    # Adicionamos as coordenadas na visualização
    colunas_mostrar = ['Estacao', 'Cidade', 'Latitude', 'Longitude', 'Data', 'Precipitacao_Max', 'Rajada_Max', 'Eventos_Extremos']
    print(df_resultados[colunas_mostrar].head(10).to_string(index=False))

# Executar o programa
if __name__ == "__main__":
    print("Iniciando análise dos dados meteorológicos...")
    
    # Carregar mapeamento de cidades (será usado se não encontrarmos nos arquivos)
    mapeamento_cidades = carregar_mapeamento_cidades()
    
    # Processar os arquivos
    processar_diretorio()
    
    # Para estações em que não foi possível encontrar a cidade no arquivo,
    # usar o mapeamento manual
    for resultado in resultados:
        if resultado['Cidade'] == "Desconhecida" and resultado['Estacao'] in mapeamento_cidades:
            resultado['Cidade'] = mapeamento_cidades[resultado['Estacao']]
    
    # Gerar a tabela de resultados
    gerar_tabela_resultados()