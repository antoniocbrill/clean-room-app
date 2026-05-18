import streamlit as st
import sqlite3
import pandas as pd
import plotly.graph_objects as go

st.set_page_config(layout=wide)

MESES = [Jan,Feb,Mar,Apr,May,Jun,Jul,Aug,Sep,Oct,Nov,Dec]
TIPOS = [Sales Actual,Clean Room Previous,Clean Room Revised]

conn = sqlite3.connect(db.db, check_same_thread=False)
c = conn.cursor()

# Tabelas
c.execute(CREATE TABLE IF NOT EXISTS simulacoes (id INTEGER PRIMARY KEY, nome TEXT))
c.execute(CREATE TABLE IF NOT EXISTS dados (sim_id INTEGER, tipo TEXT, mes TEXT, valor REAL))
c.execute(CREATE TABLE IF NOT EXISTS dias (sim_id INTEGER, mes TEXT, valor REAL))
conn.commit()

# Inicialização
if pd.read_sql(SELECT  FROM simulacoes, conn).empty
    c.execute(INSERT INTO simulacoes (nome) VALUES ('Base'))
    sim_id = c.lastrowid

    for m in MESES
        c.execute(INSERT INTO dias VALUES (,,),(sim_id,m,20))

    for t in TIPOS
        for m in MESES
            c.execute(INSERT INTO dados VALUES (,,,),(sim_id,t,m,0))
    conn.commit()

def get_sims()
    return pd.read_sql(SELECT  FROM simulacoes, conn)

def get_dados(id)
    return pd.read_sql(fSELECT  FROM dados WHERE sim_id={id}, conn)

def get_dias(id)
    return pd.read_sql(fSELECT  FROM dias WHERE sim_id={id}, conn)

# UI
st.title(📊 CLEAN ROOM – EXECUTIVE SIMULATOR)
st.caption(Todos os dados em unidades (peças))

sims = get_sims()
nomes = sims[nome].tolist()

col1, col2 = st.columns([3,1])
with col1
    sim_sel = st.selectbox(Simulação, nomes)
with col2
    if st.button(+ Nova)
        if len(nomes)  12
            base_id = sims[sims[nome]==sim_sel][id].values[0]

            c.execute(INSERT INTO simulacoes (nome) VALUES ('Nova'))
            new_id = c.lastrowid

            base_dados = get_dados(base_id)
            base_dias = get_dias(base_id)

            for _, r in base_dados.iterrows()
                c.execute(INSERT INTO dados VALUES (,,,),
                          (new_id,r.tipo,r.mes,r.valor))

            for _, r in base_dias.iterrows()
                c.execute(INSERT INTO dias VALUES (,,),
                          (new_id,r.mes,r.valor))

            conn.commit()
            st.rerun()

sim_id = sims[sims[nome]==sim_sel][id].values[0]

# KPI
dados = get_dados(sim_id)
dias = get_dias(sim_id)

def total(tipo)
    return dados[dados[tipo]==tipo][valor].sum()

def prod_dia(tipo)
    total_vol = total(tipo)
    total_dias = dias[valor].sum()
    return total_voltotal_dias if total_dias  0 else 0

k1,k2,k3,k4 = st.columns(4)
k1.metric(Total Sales, f{int(total('Sales Actual')),})
k2.metric(Total Produção, f{int(total('Clean Room Revised')),})
gap = total('Clean Room Revised') - total('Sales Actual')
k3.metric(Gap, f{int(gap),})
k4.metric(ProdDia, round(prod_dia(Clean Room Revised),1))

# Dias úteis
st.markdown(##### Dias úteis)
cols = st.columns(12)

for i,m in enumerate(MESES)
    val = dias[dias[mes]==m][valor].values[0]
    novo = cols[i].number_input(m, val, step=0.1)
    if novo != val
        c.execute(UPDATE dias SET valor= WHERE sim_id= AND mes=,
                  (novo, sim_id, m))
        conn.commit()

# Dados
st.markdown(##### Dados)

for t in TIPOS
    cols = st.columns(12)
    for i,m in enumerate(MESES)
        val = dados[(dados[tipo]==t)&(dados[mes]==m)][valor].values[0]
        novo = cols[i].number_input(f{t[6]}-{m}, int(val), step=1)
        if novo != val
            c.execute(UPDATE dados SET valor= WHERE sim_id= AND tipo= AND mes=,
                      (novo, sim_id, t, m))
            conn.commit()

# Gráfico
st.markdown(### 📈 Performance)
fig = go.Figure()

cores = {
    Sales Actualred,
    Clean Room Previousorange,
    Clean Room Revisedgreen
}

for t in TIPOS
    d = dados[dados[tipo]==t]
    fig.add_trace(go.Scatter(
        x=d[mes],
        y=d[valor],
        name=t,
        line=dict(width=3,color=cores[t]),
        mode=lines+markers
    ))

fig.update_layout(height=500)
st.plotly_chart(fig, use_container_width=True)
