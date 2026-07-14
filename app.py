import streamlit as st
import pandas as pd
import datetime
import plotly.express as px

st.set_page_config(layout="wide", page_title="Dashboard de Mídia Paga")
st.title("📊 Dashboard de Performance - Mídia Paga")

# 1. Upload da Planilha
uploaded_file = st.sidebar.file_uploader("Carregue sua planilha Excel", type=["xlsx"])

if uploaded_file:
    # Ler todas as abas (cada aba = um canal)
    excel_file = pd.ExcelFile(uploaded_file)
    abas = excel_file.sheet_names
    
    dados_totais = []
    abas_com_erro = []
    
    for aba in abas:
        df_aba = pd.read_excel(uploaded_file, sheet_name=aba)
        
        if df_aba.empty:
            continue
            
        # Normalizar nomes das colunas (remover espaços extras nas pontas)
        df_aba.columns = [str(col).strip() for col in df_aba.columns]
        
        # Tentar encontrar a coluna de data de forma inteligente
        coluna_data = None
        possiveis_nomes_data = ['Data', 'data', 'Date', 'date', 'Dia', 'dia', 'Período', 'periodo']
        for nome in possiveis_nomes_data:
            if nome in df_aba.columns:
                coluna_data = nome
                break
                
        if coluna_data:
            # Renomeia a coluna encontrada para "Data" padronizado
            df_aba = df_aba.rename(columns={coluna_data: 'Data'})
            df_aba['Data'] = pd.to_datetime(df_aba['Data'], errors='coerce')
            df_aba['Canal'] = aba # Identifica o canal pelo nome da aba
            dados_totais.append(df_aba)
        else:
            abas_com_erro.append(aba)
            
    if abas_com_erro:
        st.warning(f"⚠️ Atenção: Não encontramos uma coluna de data nas seguintes abas: {', '.join(abas_com_erro)}. Elas foram ignoradas.")
        
    if dados_totais:
        # Unificar os dados de todas as abas válidas
        df = pd.concat(dados_totais, ignore_index=True)
        
        # Limpar linhas sem data válida
        df = df.dropna(subset=['Data'])
        
        # Tentar encontrar colunas de métricas de forma inteligente
        df.columns = [col.capitalize() for col in df.columns] # Garante inicial maiúscula
        
        # Filtros de colunas disponíveis
        colunas_disponiveis = df.columns.tolist()
        
        # Definir métricas principais padrão
        metricas_padrao = ['Investimento', 'Cliques', 'Conversões']
        # Se as métricas padrão não existirem, pega as colunas numéricas disponíveis
        metricas_existentes = [m for m in metricas_padrao if m in colunas_disponiveis]
        if not metricas_existentes:
            metricas_existentes = df.select_dtypes(include=['number']).columns.tolist()
            # Remove IDs ou colunas que não fazem sentido somar
            metricas_existentes = [m for m in metricas_existentes if 'id' not in m.lower()]

        if 'Campanha' not in colunas_disponiveis:
            # Procura alguma coluna parecida com campanha
            for col in colunas_disponiveis:
                if 'campa' in col.lower():
                    df = df.rename(columns={col: 'Campanha'})
                    break
            else:
                df['Campanha'] = 'Geral' # Fallback se não existir
                
        # Atualizar colunas após possíveis renomeações
        colunas_disponiveis = df.columns.tolist()
        
        # 2. Filtros na Barra Lateral
        canais_disponiveis = df['Canal'].unique() if 'Canal' in colunas_disponiveis else ['Geral']
        campanhas_disponiveis = df['Campanha'].unique() if 'Campanha' in colunas_disponiveis else ['Geral']
        
        canais_selecionados = st.sidebar.multiselect("Filtrar por Canal", options=canais_disponiveis, default=canais_disponiveis)
        campanhas_selecionadas = st.sidebar.multiselect("Filtrar por Campanha", options=campanhas_disponiveis, default=campanhas_disponiveis)
        
        # Filtrar o dataframe
        df_filtrado = df[
            (df['Canal'].isin(canais_selecionados)) & 
            (df['Campanha'].isin(campanhas_selecionadas))
        ]
        
        if not df_filtrado.empty:
            # 3. Lógica de Semana vs Semana (Delta WoW)
            hoje = datetime.datetime.now()
            esta_semana_inicio = hoje - datetime.timedelta(days=hoje.weekday())
            semana_passada_inicio = esta_semana_inicio - datetime.timedelta(days=7)
            
            # Converter datas para comparação
            df_filtrado['Data'] = df_filtrado['Data'].dt.tz_localize(None)
            
            # Separar dados das semanas
            dados_esta_semana = df_filtrado[df_filtrado['Data'] >= esta_semana_inicio]
            dados_semana_passada = df_filtrado[(df_filtrado['Data'] >= semana_passada_inicio) & (df_filtrado['Data'] < esta_semana_inicio)]
            
            # 4. Métricas Principais (KPIs com Delta)
            st.write("### 📈 Desempenho Esta Semana vs Semana Anterior")
            
            if len(metricas_existentes) > 0:
                cols = st.columns(min(len(metricas_existentes), 4))
                for i, metrica in enumerate(metricas_existentes[:4]): # Limita a 4 colunas visuais
                    val_atual = dados_esta_semana[metrica].sum() if not dados_esta_semana.empty else 0
                    val_passado = dados_semana_passada[metrica].sum() if not dados_semana_passada.empty else 0
                    
                    # Calcular variação percentual (Delta)
                    if val_passado > 0:
                        delta = ((val_atual - val_passado) / val_passado) * 100
                    else:
                        delta = 0.0
                        
                    cols[i % len(cols)].metric(
                        label=f"Total {metrica}", 
                        value=f"{val_atual:,.2f}" if val_atual > 100 else f"{val_atual}", 
                        delta=f"{delta:.2f}% vs sem. anterior" if val_passado > 0 else "Sem dados anteriores"
                    )
            
                # 5. Gráfico Visual
                st.markdown("---")
                st.subheader("📊 Evolução Temporal")
                metrica_grafico = st.selectbox("Escolha a métrica para visualizar no gráfico", metricas_existentes)
                
                # Agrupar dados por dia e canal para o gráfico ficar limpo
                df_grafico = df_filtrado.groupby(['Data', 'Canal'])[metrica_grafico].sum().reset_index()
                
                fig = px.line(df_grafico, x='Data', y=metrica_grafico, color='Canal', title=f"Histórico de {metrica_grafico}")
                st.plotly_chart(fig, use_container_width=True)
            else:
                st.info("Nenhuma métrica numérica foi encontrada para exibir.")
        else:
            st.warning("Nenhum dado encontrado para os filtros selecionados.")
    else:
        st.error("Não foi possível carregar dados de nenhuma aba. Verifique se as colunas de data existem na sua planilha.")
else:
    st.info("Por favor, faça o upload da sua planilha na barra lateral para começar.")
