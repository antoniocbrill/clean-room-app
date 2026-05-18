import streamlit as st
import pandas as pd
import sqlite3
import plotly.graph_objects as go

st.set_page_config(layout="wide")

MESES = ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"]
TIPOS = ["Sales Actual", "Clean Room Previous", "Clean Room Revised"]

conn = sqlite3.connect("db.db", check_same_thread=False)
c = conn.cursor()

# =========================
# TABELAS
# =========================
c.execute("CREATE TABLE IF NOT EXISTS simulacoes (id INTEGER PRIMARY KEY, nome TEXT)")
c.execute("CREATE TABLE IF NOT EXISTS valores (sim_id INTEGER, tipo TEXT, mes TEXT, valor REAL)")
c.execute("CREATE TABLE IF NOT EXISTS dias (sim_id INTEGER, mes TEXT, valor REAL)")
conn.commit()

# =========================
# GARANTIR BASE COMPLETA
# =========================
def garantir_base(sim_id):

    dias_exist = pd.read_sql("SELECT * FROM dias WHERE sim_id=?", conn, params=(sim_id,))
    valores_exist = pd.read_sql("SELECT * FROM valores WHERE sim_id=?", conn, params=(sim_id,))

    for m in MESES:
        if dias_exist[dias_exist["mes"]==m].empty:
            c.execute("INSERT INTO dias VALUES (?,?,?)",(sim_id,m,20.0))

        for t in TIPOS:
            if valores_exist[(valores_exist["mes"]==m)&(valores_exist["tipo"]==t)].empty:
                c.execute("INSERT INTO valores VALUES (?,?,?,?)",(sim_id,t,m,0.0))

    conn.commit()

# =========================
# INIT
# =========================
if pd.read_sql("SELECT * FROM simulacoes", conn).empty:
    c.execute("INSERT INTO simulacoes (nome) VALUES ('Base')")
    sim_id = c.lastrowid
    garantir_base(sim_id)

# =========================
# FUNÇÕES
# =========================
def get_sims():
    return pd.read_sql("SELECT * FROM simulacoes", conn)

def get_valores(id):
    return pd.read_sql("SELECT * FROM valores WHERE sim_id=?", conn, params=(id,))

def get_dias(id):
    return pd.read_sql("SELECT * FROM dias WHERE sim_id=?", conn, params=(id,))

# =========================
# UI
# =========================
st.title("CLEAN ROOM - EXECUTIVE SIMULATOR")
st.caption("Todos os dados referem-se a unidades (pecas)")

sims = get_sims()
nomes = sims["nome"].tolist()

col1,col2 = st.columns([3,1])

with col1:
    sim_sel = st.selectbox("Simulação", nomes)

with col2:
    if st.button("+ Nova") and len(nomes) < 12:
        base_id = sims[sims["nome"]==sim_sel]["id"].values[0]
        c.execute("INSERT INTO simulacoes (nome) VALUES ('Nova')")
        new_id = c.lastrowid
        garantir_base(new_id)
        conn.commit()
        st.success("Nova simulação criada")

sim_id = sims[sims["nome"]==sim_sel]["id"].values[0]
garantir_base(sim_id)

dados = get_valores(sim_id)
dias = get_dias(sim_id)

updated = False

# =========================
# DIAS
# =========================
st.markdown("### Dias úteis")

cols = st.columns(12)

for i,m in enumerate(MESES):

    linha = dias[dias["mes"]==m]

    val = float(linha["valor"].values[0]) if not linha.empty else 20.0

    novo = cols[i].number_input(m, value=val, step=0.1, key=f"d_{m}")

    if novo != val:
        c.execute("UPDATE dias SET valor=? WHERE sim_id=? AND mes=?", (novo,sim_id,m))
        updated = True

# =========================
# VOLUMES
# =========================
st.markdown("### Volumes")

for t in TIPOS:
    st.markdown(f"**{t}**")
    cols = st.columns(12)

    for i,m in enumerate(MESES):

        linha = dados[(dados["tipo"]==t)&(dados["mes"]==m)]
        val = float(linha["valor"].values[0]) if not linha.empty else 0.0

        novo = cols[i].number_input(m, value=val, step=100.0, format="%.0f", key=f"{t}_{m}")

        if novo != val:
            c.execute("UPDATE valores SET valor=? WHERE sim_id=? AND tipo=? AND mes=?",
                      (novo,sim_id,t,m))
            updated = True

if updated:
    conn.commit()

# =========================
# PRODUÇÃO DIÁRIA
# =========================
st.markdown("### Produção diária")

for t in TIPOS:
    valores_mes = []
    for m in MESES:

        v = dados[(dados["tipo"]==t)&(dados["mes"]==m)]
        d = dias[dias["mes"]==m]

        v = float(v["valor"].values[0]) if not v.empty else 0
        d = float(d["valor"].values[0]) if not d.empty else 1

        valores_mes.append(round(v/d,2))

    st.write(f"{t}: {valores_mes}")

# =========================
# KPI
# =========================
st.markdown("### Indicadores")

def total(tipo):
    df = dados[dados["tipo"]==tipo]
    return float(df["valor"].sum())

k1,k2,k3 = st.columns(3)

k1.metric("Total Sales", int(total("Sales Actual")))
k2.metric("Total Produção", int(total("Clean Room Revised")))
k3.metric("Gap", int(total("Clean Room Revised")-total("Sales Actual")))

# =========================
# GRAFICO
# =========================
st.markdown("### Gráfico")

fig = go.Figure()

for t,color in zip(TIPOS,["red","orange","green"]):
    df = dados[dados["tipo"]==t]
    fig.add_trace(go.Scatter(x=df["mes"], y=df["valor"], name=t, line=dict(color=color)))

st.plotly_chart(fig, use_container_width=True)
