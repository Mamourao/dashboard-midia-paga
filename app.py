import streamlit as st
import pandas as pd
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
        
        # Tentar encontrar a coluna de semana de forma inteligente
        coluna_semana = None
        possiveis_nomes_semana = ['Semana', 'semana', 'Week', 'week', 'Semanas', 'semanas']
        for nome in possiveis_nomes_semana:
            if nome in df_aba.columns:
                coluna_semana = nome
                break
                
        if coluna_semana:
            # Renomeia a coluna encontrada para "Semana" padronizado
            df_aba = df_aba.rename(columns={coluna_semana: 'Semana'})
            df_aba['Canal'] = aba # Identifica o canal pelo nome da aba
            dados_totais.append(df_aba)
        else:
            # Se não achou 'Semana', tenta buscar 'Data' como plano B
            possiveis_nomes_data = ['Data', 'data', 'Date', 'date', 'Dia', 'dia', 'Período', 'periodo']
            coluna_data = None
            for nome in possiveis_nomes_data:
                if nome in df_aba.columns:
                    coluna_data = nome
                    break
            if coluna_data:
                df_aba = df_aba.rename(columns={coluna_data: 'Semana'})
                df_aba['Canal'] = aba
                dados_totais.append(df_aba)
            else:
                abas_com_erro.append(aba)
            
    if abas_com_erro:
        st.warning(f"⚠️ Atenção: Não encontramos uma coluna de 'Semana' ou 'Data' nas seguintes abas: {', '.join(abas_com_erro)}. Elas foram ignoradas.")
        
    if dados_totais:
        # Unificar os dados de todas as abas válidas
        df = pd.concat(dados_totais, ignore_index=True)
        
        # Garantir que as colunas fiquem padronizadas com a primeira letra maiúscula
        df.columns = [col.capitalize() for col in df.columns]
        
        colunas_disponiveis = df.columns.tolist()
        
        # Tentar encontrar colunas de métricas numéricas automaticamente
        metricas_padrao = ['Investimento', 'Cliques', 'Conversões', 'Custo', 'Impressões']
        metricas_existentes = [m for m in metricas_padrao if m in colunas_disponiveis]
        if not metricas_existentes:
            metricas_existentes = df.select_dtypes(include=['number']).columns.tolist()
            metricas_existentes = [m for m in metricas_existentes if 'id' not in m.lower()]

        if 'Campanha' not in colunas_disponiveis:
            for col in colunas_disponiveis:
                if 'campa' in col.lower():
                    df = df.rename(columns={col: 'Campanha'})
                    break
            else:
                df['Campanha'] = 'Geral'
                
        # Atualizar colunas disponíveis após renomeações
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
            # Ordenar as semanas para descobrir a última e a penúltima
            semanas_ordenadas = sorted(df_filtrado['Semana'].unique())
            
            if len(semanas_ordenadas) >= 1:
                ultima_semana = semanas_ordenadas[-1]
                semana_anterior = semanas_ordenadas[-2] if len(semanas_ordenadas) > 1 else None
                
                # Separar dados das duas semanas de interesse
                dados_ultima_semana = df_filtrado[df_filtrado['Semana'] == ultima_semana]
                dados_semana_anterior = df_filtrado[df_filtrado['Semana'] == semana_anterior] if semana_anterior else pd.DataFrame()
                
                # 3. Métricas Principais (KPIs com Delta)
                txt_semana_anterior = f"vs {semana_anterior}" if semana_anterior else "Sem semana anterior cadastrada"
                st.write(f"### 📈 Desempenho da última cadastrada: **{ultima_semana}** ({txt_semana_anterior})")
                
                if len(metricas_existentes) > 0:
                    cols = st.columns(min(len(metricas_existentes), 4))
                    for i, metrica in enumerate(metricas_existentes[:4]):
                        val_atual = dados_ultima_semana[metrica].sum() if not dados_ultima_semana.empty else 0
                        val_passado = dados_semana_anterior[metrica].sum() if not dados_semana_anterior.empty else 0
                        
                        # Calcular variação percentual (Delta)
                        if val_passado > 0:
                            delta = ((val_atual - val_passado) / val_passado) * 100
                        else:
                            delta = 0.0
                            
                        cols[i % len(cols)].metric(
                            label=f"Total {metrica}", 
                            value=f"{val_atual:,.2f}" if val_atual > 100 else f"{val_atual}", 
                            delta=f"{delta:.2f}% vs anterior" if val_passado > 0 else "Sem dados anteriores"
                        )
                
                    # 4. Gráfico de Evolução Semanal
                    st.markdown("---")
                    st.subheader("📊 Evolução por Semana")
                    metrica_grafico = st.selectbox("Escolha a métrica para visualizar no gráfico", metricas_existentes)
                    
                    # Agrupar dados por Semana e Canal para gerar o gráfico correto
                    df_grafico = df_filtrado.groupby(['Semana', 'Canal'])[metrica_grafico].sum().reset_index()
                    
                    fig = px.line(df_grafico, x='Semana', y=metrica_grafico, color='Canal', title=f"Histórico de {metrica_grafico} por Semana", markers=True)
                    st.plotly_chart(fig, use_container_width=True)
                else:
                    st.info("Nenhuma métrica numérica foi encontrada para exibir.")
            else:
                st.warning("Não há semanas suficientes registradas na planilha.")
        else:
            st.warning("Nenhum dado encontrado para os filtros selecionados.")
    else:
        st.error("Não foi possível carregar dados. Verifique se as colunas de data/semana existem na sua planilha.")
else:
    st.info("Por favor, faça o upload da sua planilha na barra lateral para começar.")
