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
    for aba in abas:
        df_aba = pd.read_excel(uploaded_file, sheet_name=aba)
        df_aba['Canal'] = aba # Identifica o canal pelo nome da aba
        dados_totais.append(df_aba)
    
    # Unificar os dados de todas as abas
    df = pd.concat(dados_totais, ignore_index=True)
    df['Data'] = pd.to_datetime(df['Data'])
    
    # 2. Filtros na Barra Lateral
    canais_selecionados = st.sidebar.multiselect("Filtrar por Canal", options=df['Canal'].unique(), default=df['Canal'].unique())
    campanhas_selecionadas = st.sidebar.multiselect("Filtrar por Campanha", options=df['Campanha'].unique(), default=df['Campanha'].unique())
    
    # Filtrar o dataframe
    df_filtrado = df[(df['Canal'].isin(canais_selecionados)) & (df['Campanha'].isin(campanhas_selecionadas))]
    
    # 3. Lógica de Semana vs Semana (Delta WoW)
    hoje = datetime.datetime.now()
    esta_semana_inicio = hoje - datetime.timedelta(days=hoje.weekday())
    semana_passada_inicio = esta_semana_inicio - datetime.timedelta(days=7)
    
    # Separar dados das semanas
    dados_esta_semana = df_filtrado[df_filtrado['Data'] >= esta_semana_inicio]
    dados_semana_passada = df_filtrado[(df_filtrado['Data'] >= semana_passada_inicio) & (df_filtrado['Data'] < esta_semana_inicio)]
    
    # 4. Métricas Principais (KPIs com Delta)
    metricas = ['Investimento', 'Cliques', 'Conversões']
    cols = st.columns(len(metricas))
    
    for i, metrica in enumerate(metricas):
        val_atual = dados_esta_semana[metrica].sum()
        val_passado = dados_semana_passada[metrica].sum()
        
        # Calcular variação percentual (Delta)
        if val_passado > 0:
            delta = ((val_atual - val_passado) / val_passado) * 100
        else:
            delta = 0.0
            
        cols[i].metric(label=f"Total {metrica}", value=f"{val_atual:,.2f}", delta=f"{delta:.2f}% vs sem. anterior")
        
    # 5. Gráfico Visual
    st.subheader("Evolução Desempenho por Canal")
    metrica_grafico = st.selectbox("Escolha a métrica para o gráfico", metricas)
    fig = px.line(df_filtrado, x='Data', y=metrica_grafico, color='Canal', title=f"Histórico de {metrica_grafico}")
    st.plotly_chart(fig, use_container_width=True)
    
else:
    st.info("Por favor, faça o upload da sua planilha na barra lateral para começar.")
