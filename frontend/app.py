"""Painel de sinistros de Campinas, alimentado pela FastAPI/MongoDB."""
import math
import os

import networkx as nx
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import requests
import streamlit as st

API = os.getenv('API_URL', 'http://localhost:8000').rstrip('/')
MESES = ['Janeiro', 'Fevereiro', 'Março', 'Abril', 'Maio', 'Junho',
         'Julho', 'Agosto', 'Setembro', 'Outubro', 'Novembro', 'Dezembro']
DIAS = ['Segunda', 'Terça', 'Quarta', 'Quinta', 'Sexta', 'Sábado', 'Domingo']
LIMITE_FROTA = 5000

st.set_page_config(page_title='Campinas em Movimento', page_icon='🚦', layout='wide')
st.markdown("""
<style>
.block-container{padding-top:1.7rem;max-width:1330px}
.headerline{font-size:13px;color:#9ca9bf;letter-spacing:2px;text-transform:uppercase}
</style>""", unsafe_allow_html=True)


def get(path, params=None):
    try:
        resposta = requests.get(f'{API}/api/{path}', params=params, timeout=12)
        resposta.raise_for_status()
        return resposta.json()
    except requests.RequestException as exc:
        st.error(f'Não foi possível consultar a API: {exc}. Verifique se a FastAPI está rodando na porta 8000.')
        st.stop()


def asframe(registros):
    return pd.DataFrame(registros or [])


def show_chart(fig, bottom=36):
    fig.update_layout(
        margin=dict(l=12, r=12, t=25, b=bottom),
        height=385,
        legend_title_text='',
    )
    st.plotly_chart(fig, width='stretch', config={'displayModeBar': False})


def fig_network(data):
    arestas = data.get('arestas', [])
    if not arestas:
        return None
    graph = nx.Graph()
    for aresta in arestas:
        origem = 'S: ' + str(aresta['origem'])
        destino = 'V: ' + str(aresta['destino'])
        graph.add_node(origem, kind='Sinistro', label=str(aresta['origem']))
        graph.add_node(destino, kind='Veículo', label=str(aresta['destino']))
        graph.add_edge(origem, destino, weight=aresta['peso'])
    pos = nx.spring_layout(graph, seed=2026, k=1.1 / max(1, math.sqrt(len(graph.nodes))))
    traces = []
    for origem, destino, dados in graph.edges(data=True):
        xa, ya = pos[origem]
        xb, yb = pos[destino]
        traces.append(go.Scatter(
            x=[xa, xb], y=[ya, yb], mode='lines',
            line=dict(color='#64748b', width=0.7 + min(dados['weight'] / 30, 4)),
            hoverinfo='text',
            text=f'{graph.nodes[origem]["label"]} ↔ {graph.nodes[destino]["label"]}: {dados["weight"]} registros',
            showlegend=False,
        ))
    for kind, color in [('Sinistro', '#60a5fa'), ('Veículo', '#f59e0b')]:
        nodes = [node for node in graph.nodes if graph.nodes[node]['kind'] == kind]
        traces.append(go.Scatter(
            x=[pos[node][0] for node in nodes],
            y=[pos[node][1] for node in nodes],
            mode='markers+text', name=kind,
            text=[graph.nodes[node]['label'][:23] for node in nodes],
            textposition='top center', textfont=dict(size=9),
            marker=dict(color=color, size=14), hoverinfo='text',
            hovertext=[graph.nodes[node]['label'] for node in nodes],
        ))
    fig = go.Figure(data=traces)
    fig.update_layout(
        height=560, margin=dict(l=8, r=8, t=10, b=10),
        xaxis=dict(visible=False), yaxis=dict(visible=False),
        legend=dict(orientation='h'), hovermode='closest',
    )
    return fig


st.markdown('<div class="headerline">PROJETO DE EXTENSÃO · PUC-CAMPINAS</div>', unsafe_allow_html=True)
st.title('🚦 Campinas em Movimento')
st.write('Análise de sinistros de trânsito e da frota de veículos de Campinas (SP).')
st.caption('**Infosiga / Detran-SP:** sinistros, veículos envolvidos e pessoas registradas em 2025.  '
           '**Senatran / Ministério dos Transportes:** frota registrada em setembro de 2026.')

with st.sidebar:
    st.header('Dados do projeto')
    resposta_anos = get('anos')
    anos_disponiveis = resposta_anos.get('anos', [])
    if anos_disponiveis:
        st.selectbox('Ano dos sinistros (Infosiga)', anos_disponiveis,
                     index=len(anos_disponiveis) - 1, key='ano_sinistros')
        if len(anos_disponiveis) == 1:
            st.caption(f'Período analisado: {anos_disponiveis[0]}. Outros anos do arquivo original não foram importados para este recorte.')
    else:
        st.warning('Ainda não há anos de sinistros no banco.')
    st.divider()
    st.markdown('**Infosiga — Detran-SP**')
    st.caption('Sinistros, veículos envolvidos e pessoas registradas. O filtro de ano se aplica a essas informações.')
    st.markdown('**Senatran — Ministério dos Transportes**')
    st.caption('Frota de Campinas em setembro/2026. É uma base separada e não muda com o filtro de ano.')
    st.divider()
    st.write('**Grupo:** Henry Demetrio, Cauã Ricci Meneguetti, Rodrigo Andrino e Filipe Asaph')
    st.write('**ODS:** 3 · Saúde e Bem-Estar | 11 · Cidades e Comunidades Sustentáveis')
    st.caption('O painel consulta a API a cada 20 segundos enquanto estiver aberto.')
    if st.button('Atualizar agora', width='stretch'):
        st.rerun()


@st.fragment(run_every='20s')
def live_dashboard():
    ano = st.session_state.get('ano_sinistros')
    if ano is None:
        st.info('Importe os dados de sinistros no MongoDB para visualizar o painel.')
        return
    parametros = {'ano': ano}
    resumo = get('overview', parametros)
    dados = get('charts', parametros)
    relacoes = get('grafo', parametros)

    if resumo['sinistros'] == 0:
        st.warning(f'Não há sinistros registrados para {ano}.')
        return

    c1, c2, c3, c4 = st.columns(4)
    c1.metric(f'Sinistros ({ano})', f"{resumo['sinistros']:,}".replace(',', '.'))
    c2.metric(f'Veículos envolvidos ({ano})', f"{resumo['veiculos_envolvidos']:,}".replace(',', '.'))
    c3.metric(f'Pessoas registradas ({ano})', f"{resumo['pessoas']:,}".replace(',', '.'))
    c4.metric('Frota total (set/2026)', f"{resumo['frota_set_2026']:,}".replace(',', '.'))
    st.caption('Os três primeiros números são registros do Infosiga. A frota é da Senatran e tem outra data de referência.')
    st.divider()

    coluna1, coluna2 = st.columns(2)
    with coluna1:
        st.subheader(f'01 · Quantidade de sinistros por mês — {ano}')
        df = asframe(dados['mensal'])
        if not df.empty:
            df['mes'] = pd.to_numeric(df['mes'], errors='coerce')
            df = df[df['mes'].between(1, 12)].sort_values('mes').copy()
            df['mes_nome'] = df['mes'].apply(lambda numero: MESES[int(numero) - 1])
            fig = px.line(df, x='mes_nome', y='total', markers=True,
                          labels={'mes_nome': 'Mês', 'total': 'Quantidade de sinistros'})
            fig.update_xaxes(categoryorder='array', categoryarray=MESES, tickangle=-45)
            show_chart(fig, bottom=85)
        else:
            st.info('Sem registros mensais.')
        st.caption(f'Total de sinistros registrados em cada mês de {ano}. Fonte: Infosiga.')
    with coluna2:
        st.subheader(f'02 · Quantidade de sinistros por horário — {ano}')
        df = asframe(dados['horarios'])
        if not df.empty:
            df['hora'] = pd.to_numeric(df['hora'], errors='coerce')
            df = df.sort_values('hora')
            fig = px.bar(df, x='hora', y='total',
                         labels={'hora': 'Hora do dia', 'total': 'Quantidade de sinistros'})
            fig.update_xaxes(tickmode='array', tickvals=list(range(0, 24, 2)),
                             ticktext=[f'{h:02d}h' for h in range(0, 24, 2)])
            show_chart(fig)
        else:
            st.info('Horários não informados na fonte.')
        st.caption(f'Total de sinistros em cada horário ao longo de {ano}. **Não é média.** Fonte: Infosiga.')

    coluna1, coluna2 = st.columns(2)
    with coluna1:
        st.subheader(f'03 · Quantidade de sinistros por dia da semana — {ano}')
        df = asframe(dados['semana'])
        if not df.empty:
            df['dia'] = pd.to_numeric(df['dia'], errors='coerce')
            df = df[df['dia'].between(0, 6)].copy()
            df['dia_nome'] = df['dia'].apply(lambda numero: DIAS[int(numero)])
            fig = px.bar(df, y='dia_nome', x='total', orientation='h',
                         category_orders={'dia_nome': DIAS},
                         labels={'dia_nome': 'Dia da semana', 'total': 'Quantidade de sinistros'})
            show_chart(fig)
        else:
            st.info('Sem dias da semana válidos.')
        st.caption(f'Total acumulado por dia da semana em {ano}, não média diária. Fonte: Infosiga.')
    with coluna2:
        st.subheader(f'04 · Tipos de sinistro — {ano}')
        df = asframe(dados['tipos'])
        if not df.empty:
            fig = px.pie(df, names='categoria', values='total', hole=.47)
            show_chart(fig)
        else:
            st.info('Sem informações sobre os tipos de sinistro.')
        st.caption(f'Distribuição dos sinistros por categoria em {ano}. Fonte: Infosiga.')

    coluna1, coluna2 = st.columns(2)
    with coluna1:
        st.subheader(f'05 · Pessoas por gravidade registrada — {ano}')
        df = asframe(dados['gravidade'])
        if not df.empty:
            fig = px.bar(df, x='categoria', y='total',
                         labels={'categoria': 'Gravidade', 'total': 'Quantidade de pessoas'})
            show_chart(fig)
        else:
            st.info('Sem registros de pessoas na base.')
        st.caption('Contagem de registros de pessoas por classificação de gravidade, não quantidade de sinistros. Fonte: Infosiga.')
    with coluna2:
        st.subheader(f'06 · Veículos envolvidos por tipo — {ano}')
        df = asframe(dados['veiculos'])
        if not df.empty:
            fig = px.bar(df, x='total', y='categoria', orientation='h',
                         labels={'categoria': 'Tipo de veículo', 'total': 'Veículos envolvidos'})
            show_chart(fig)
        else:
            st.info('Sem registros de veículos envolvidos.')
        st.caption('Veículos associados aos sinistros, não a frota total da cidade. Fonte: Infosiga.')

    coluna1, coluna2 = st.columns(2)
    with coluna1:
        st.subheader(f'07 · Vias com mais sinistros — {ano}')
        df = asframe(dados['vias'])
        if not df.empty:
            fig = px.bar(df, y='categoria', x='total', orientation='h',
                         labels={'categoria': 'Via', 'total': 'Quantidade de sinistros'})
            show_chart(fig)
        else:
            st.info('Não há informações de vias.')
        st.caption(f'As 12 vias com mais registros em {ano}, entre aquelas com localização informada. Fonte: Infosiga.')
    with coluna2:
        st.subheader('08 · Frota por tipo — set/2026 (mais de 5 mil veículos)')
        df = asframe(dados['frota'])
        if not df.empty:
            df['total'] = pd.to_numeric(df['total'], errors='coerce')
            df = df[df['total'] > LIMITE_FROTA].copy()
        if not df.empty:
            fig = px.treemap(df, path=['categoria'], values='total')
            fig.update_traces(hovertemplate='<b>%{label}</b><br>Veículos: %{value:,.0f}<extra></extra>')
            show_chart(fig)
        else:
            st.info('Não há categorias de frota com mais de 5.000 veículos.')
        st.caption('Fonte: Senatran, setembro/2026. Somente categorias acima de 5.000 veículos aparecem; o total da frota considera todas.')

    st.divider()
    st.subheader(f'Grafo · Tipos de sinistro e veículos envolvidos — {ano}')
    st.caption(f'Fonte: Infosiga, {ano}. {relacoes.get("definicao", "")}')
    grafo = fig_network(relacoes)
    if grafo:
        st.plotly_chart(grafo, width='stretch', config={'displayModeBar': False})
    else:
        st.info('Não há relações para montar o grafo.')

    with st.expander('Sobre os dados e as limitações', expanded=False):
        st.markdown(f'''- **Infosiga / Detran-SP:** sinistros, pessoas e veículos envolvidos em Campinas no ano selecionado ({ano}).
- **Senatran / Ministério dos Transportes:** frota de veículos de Campinas em setembro de 2026.
- São períodos diferentes. A frota não é usada para calcular taxas de sinistros de 2025.
- Os gráficos mostram **contagens de registros**, não médias.
- O gráfico de frota mostra apenas categorias com mais de 5.000 veículos; as demais continuam no total da frota.
- Informações ausentes não são estimadas.
- O painel consulta a FastAPI, que obtém os dados do MongoDB Atlas; os CSVs não são lidos pelo frontend.''')


live_dashboard()
st.caption('Fontes: Detran-SP / Infosiga e Ministério dos Transportes / Senatran. Projeto acadêmico de extensão.')
