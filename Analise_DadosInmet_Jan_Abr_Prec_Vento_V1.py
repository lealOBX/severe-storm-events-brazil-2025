import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import Circle
import matplotlib.patheffects as path_effects

# Para interatividade ao passar o mouse
try:
    import mplcursors
except ImportError:
    print("AVISO: A biblioteca 'mplcursors' não está instalada. Para interatividade ao passar o mouse, instale com:")
    print("pip install mplcursors")

def create_circular_impact_chart(csv_file_path, delimiter=None, encoding='utf-8'):
    """
    Cria um gráfico circular de impacto baseado em dados de eventos extremos.
    
    Parameters:
    -----------
    csv_file_path : str
        Caminho completo para o arquivo CSV contendo os dados de eventos extremos
    delimiter : str, optional
        Delimitador usado no arquivo CSV. Se None, tentará detectar automaticamente.
    encoding : str, optional
        Codificação do arquivo. Padrão é 'utf-8'.
    """
    try:
        # Carregar dados
        print(f"Carregando dados do arquivo: {csv_file_path}")
        
        # Detectar delimitador automaticamente, se não fornecido
        if delimiter is None:
            with open(csv_file_path, 'r', encoding=encoding) as f:
                sample = f.read(4096)  # Ler os primeiros 4KB para amostra
            
            possible_delimiters = [',', ';', '\t', '|']
            delimiter_counts = {d: sample.count(d) for d in possible_delimiters}
            delimiter = max(delimiter_counts, key=delimiter_counts.get)
            print(f"Delimitador detectado: '{delimiter}'")
        
        df = pd.read_csv(
            csv_file_path, 
            delimiter=delimiter, 
            encoding=encoding,
            quotechar='"',
            escapechar='\\',
            on_bad_lines='warn'
        )
        
        print(f"Colunas detectadas: {list(df.columns)}")
        print(f"Dimensões do DataFrame: {df.shape[0]} linhas x {df.shape[1]} colunas")
        
        # Verificar colunas necessárias
        required_cols = ['Cidade', 'Precipitacao_Max', 'Rajada_Max']
        missing_required = [col for col in required_cols if col not in df.columns]
        
        if missing_required:
            print(f"AVISO: Colunas necessárias não encontradas: {missing_required}")
            # Tentar mapear nomes de colunas similares
            col_mapping = {}
            for col in df.columns:
                if 'cidade' in col.lower() or 'munic' in col.lower():
                    col_mapping['Cidade'] = col
                elif 'esta' in col.lower() or 'posto' in col.lower():
                    col_mapping['Estacao'] = col
                elif 'precip' in col.lower() or 'chuva' in col.lower():
                    col_mapping['Precipitacao_Max'] = col
                elif 'rajada' in col.lower() or 'vento' in col.lower():
                    col_mapping['Rajada_Max'] = col
            
            if col_mapping:
                print(f"Mapeamento de colunas: {col_mapping}")
                df = df.rename(columns={v: k for k, v in col_mapping.items()})
        
        # Converter colunas para numérico, se necessário
        for col in ['Precipitacao_Max', 'Rajada_Max']:
            if df[col].dtype == 'object':
                df[col] = df[col].str.replace(',', '.').astype(float)
        
        # Cálculo do impacto combinado
        max_precip = df['Precipitacao_Max'].max()
        max_rajada = df['Rajada_Max'].max()
        
        df['ImpactoCombinado'] = (
            df['Precipitacao_Max'] / max_precip * 0.7 + 
            df['Rajada_Max'] / max_rajada * 0.3
        )
        
        # Função para categorizar
        def categorize_impact(impact):
            if impact > 0.7:
                return "Crítico"
            elif impact > 0.6:
                return "Severo"
            elif impact > 0.5:
                return "Alto"
            elif impact > 0.4:
                return "Moderado"
            else:
                return "Baixo"
        
        df['Categoria'] = df['ImpactoCombinado'].apply(categorize_impact)
        df = df.sort_values('ImpactoCombinado', ascending=False).reset_index(drop=True)
        df['Rank'] = df.index + 1
        
        # Escala para visualização
        df['ValorEscala'] = df['ImpactoCombinado'] * 900 + 100
        df['Impacto'] = (df['ImpactoCombinado'] * 100).round().astype(int)
        
        # Cores por categoria
        colors = {
            "Crítico": "#FF3D7F",
            "Severo": "#FF9E00",
            "Alto": "#7986CB",
            "Moderado": "#4FC3F7",
            "Baixo": "#81C784"
        }
        
        # Criar figura e eixo polar (figsize menor)
        plt.figure(figsize=(10, 10))
        ax = plt.subplot(111, polar=True)
        
        inner_radius = 1.5
        outer_radius = 6
        
        # Adicionar círculos de referência
        reference_values = [200, 400, 600, 800, 1000]
        for value in reference_values:
            radius = inner_radius + (outer_radius - inner_radius) * (value - 100) / 900
            circle = Circle(
                (0, 0), radius, 
                transform=ax.transData._b, 
                fill=False, edgecolor='lightgray', 
                linestyle='-', linewidth=0.5
            )
            ax.add_patch(circle)
            
            impacto_value = round((value - 100) / 900 * 100)
            text = ax.text(
                0, radius, f"{impacto_value}%", 
                ha='center', va='center', fontsize=8, color='gray'
            )
            text.set_path_effects([path_effects.withStroke(linewidth=2, foreground='white')])
        
        # Plotar linhas para cada município
        for i, row in df.iterrows():
            theta = 2 * np.pi * i / len(df)
            r_inner = inner_radius
            r_outer = inner_radius + (outer_radius - inner_radius) * (row['ValorEscala'] - 100) / 900
            ax.plot([theta, theta], [r_inner, r_outer], color=colors[row['Categoria']], linewidth=1.5)
        
        # Plotar pontos para cada município
        scatter_points = []
        for i, row in df.iterrows():
            theta = 2 * np.pi * i / len(df)
            r_outer = inner_radius + (outer_radius - inner_radius) * (row['ValorEscala'] - 100) / 900
            point_size = max(30, min(100, row['Impacto'] * 1.5))
            point = ax.scatter(
                theta, r_outer, s=point_size, 
                color=colors[row['Categoria']], 
                edgecolor='white', linewidth=0.5, 
                zorder=5, alpha=0.9
            )
            scatter_points.append(point)
        
        # Adicionar rótulos com rotação ajustada
        for i, row in df.iterrows():
            theta = 2 * np.pi * i / len(df)
            r_outer = inner_radius + (outer_radius - inner_radius) * (row['ValorEscala'] - 100) / 900
            
            label = row['Cidade'] if 'Cidade' in df.columns else row['Estacao']
            font_size = 8 if row['Categoria'] in ["Crítico", "Severo"] else 7
            
            # Aumentar o espaçamento para evitar sobreposição
            r_label = r_outer + 1.3  # Ajuste conforme desejar

            angle_deg = np.degrees(theta)
            # Ajuste para evitar texto de cabeça para baixo
            if angle_deg > 90:
                angle_deg -= 180
            elif angle_deg < -90:
                angle_deg += 180

            text = ax.text(
                theta, r_label, label, 
                fontsize=font_size, ha='center', va='center',
                rotation=angle_deg
            )
            text.set_path_effects([path_effects.withStroke(linewidth=3, foreground='white')])
        
        # Círculo interno
        inner_circle = Circle(
            (0, 0), inner_radius, 
            transform=ax.transData._b,
            fill=True, facecolor='#f8f9fa', 
            edgecolor='#e9ecef'
        )
        ax.add_patch(inner_circle)
        
        # Configurações do eixo
        ax.set_yticklabels([])
        ax.set_xticklabels([])
        ax.grid(False)
        
        # Título
        plt.title(
            'Municípios Impactados por Precipitação Severa com Rajadas de Vento', 
            fontsize=13, fontweight='bold', pad=10
        )
        
        # Legenda no canto superior direito
        legend_elements = [
            plt.Line2D(
                [0], [0], marker='o', color='w', 
                markerfacecolor=color, markersize=10, label=category
            ) 
            for category, color in colors.items()
        ]
        ax.legend(
            handles=legend_elements, 
            loc='lower right',  # canto superior direito
            title='Categorias de Impacto', 
            title_fontsize=8, 
            fontsize=8, 
            framealpha=0.9
        )
        
        # Informações sobre categorias
        category_counts = df['Categoria'].value_counts().to_dict()
        category_info = []
        for cat in ["Crítico", "Severo", "Alto", "Moderado", "Baixo"]:
            count = category_counts.get(cat, 0)
            category_info.append(f"{cat}: {count} municípios")
        
        info_text = (
            f"Total de {len(df)} municípios impactados\n"
            f"Distribuição por categoria:\n  " + "\n  ".join(category_info)
        )
        plt.figtext(0.02, 0.02, info_text, fontsize=9, wrap=True)
        
        plt.figtext(
            0.02, 0.15, 
            "Como interpretar: Quanto mais longe do centro,\n"
            "maior o impacto combinado de precipitação\n"
            "severa e rajadas de vento.", 
            fontsize=9, wrap=True
        )
        plt.figtext(
            0.5, 0.01, 
            "Passe o mouse sobre os pontos para ver detalhes completos\n"
            "Os nomes de todas as estações são mostrados no gráfico", 
            ha='center', fontsize=9
        )
        
        # Interatividade com hover (mplcursors)
        try:
            cursor = mplcursors.cursor(scatter_points, hover=True)
            @cursor.connect("add")
            def on_hover(sel):
                idx = sel.target.index
                row = df.iloc[idx]
                hover_text = f"Cidade: {row['Cidade']}\n"
                if 'Cidade' in df.columns:
                    hover_text += f"Estação: {row['Cidade']}\n"
                hover_text += f"Posição: {row['Rank']}º\n"
                hover_text += f"Precipitação: {row['Precipitacao_Max']:.1f} mm\n"
                hover_text += f"Rajada: {row['Rajada_Max']:.1f} m/s\n"
                hover_text += f"Impacto: {row['Impacto']}%\n"
                hover_text += f"Categoria: {row['Categoria']}"
                
                sel.annotation.set_text(hover_text)
                sel.annotation.get_bbox_patch().set(fc="white", alpha=0.9)
        except NameError:
            print("Funcionalidade de hover não disponível. Instale 'mplcursors' para habilitar.")
        
        plt.tight_layout()
        
        # Função para clique no gráfico
        def on_click(event):
            if event.inaxes == ax:
                theta = np.arctan2(event.ydata, event.xdata)
                if theta < 0:
                    theta += 2 * np.pi
                idx = int(theta / (2 * np.pi) * len(df))
                if idx >= len(df):
                    idx = len(df) - 1
                row = df.iloc[idx]
                
                print("\n===== Detalhes do Município =====")
                print(f"Cidade: {row['Cidade']}")
                if 'Cidade' in row:
                    print(f"Estação: {row['Cidade']}")
                print(f"Posição: {row['Rank']}º")
                print(f"Precipitação: {row['Precipitacao_Max']:.1f} mm")
                print(f"Rajada Máxima: {row['Rajada_Max']:.1f} m/s")
                print(f"Índice de Impacto: {row['Impacto']}%")
                print(f"Categoria: {row['Categoria']}")
                print("================================")
        
        plt.gcf().canvas.mpl_connect('button_press_event', on_click)
        plt.show()
        
        # Estatísticas de retorno
        stats = {
            "total_municipios": len(df),
            "max_precipitacao": max_precip,
            "max_rajada": max_rajada,
            "distribuicao": {
                cat: sum(df['Categoria'] == cat) for cat in colors.keys()
            }
        }
        return stats

    except Exception as e:
        print(f"Erro ao processar o arquivo: {e}")
        return None


# Exemplo de uso
if __name__ == "__main__":
    csv_file = r"C:\Users\andre\Desktop\resultados_eventos_extremos_QGIS.csv"
    
    # Verificar se mplcursors está instalado
    try:
        import mplcursors
    except ImportError:
        print("\nPara habilitar a interatividade ao passar o mouse, instale a biblioteca mplcursors:")
        print("pip install mplcursors")
    
    delimiter = ';'
    stats = create_circular_impact_chart(csv_file, delimiter=delimiter)
    
    if stats:
        print("\nEstatísticas gerais:")
        print(f"Total de municípios impactados: {stats['total_municipios']}")
        print(f"Precipitação máxima registrada: {stats['max_precipitacao']:.1f} mm")
        print(f"Rajada máxima registrada: {stats['max_rajada']:.1f} m/s")
        print("\nDistribuição por categoria:")
        for cat, count in stats['distribuicao'].items():
            print(f"  {cat}: {count} municípios")
