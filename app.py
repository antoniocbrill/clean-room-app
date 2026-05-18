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
# DADOS INICIAIS (BASE REALISTA)
# =========================
def criar_base():
    c.execute("INSERT INTO simulacoes (nome) VALUES ('Base')")
    sim_id = c.lastrowid

    dias_base = [20,20,22,20,21,22,21,23,21,22,20,21]

    sales = [300,350,400,380,420,450,480,500,470,490,510,530]
    previous = [320,340,390,370,410,430,460,480,460,480,500,520]
    revised = [310,360,410,400,430,470,500,520,490,510,530,550]

    for i,m in enumerate(MESES):
        c.execute("INSERT INTO dias VALUES (?,?,?)",(sim_id,m,float(dias_base[i])))

        c.execute("INSERT INTO valores VALUES (?,?,?,?)",(sim_id,"Sales Actual",m,float(sales[i])))
        c.execute("INSERT INTO valores VALUES (?,?,?,?)",(sim_id,"Clean Room Previous",m,float(previous[i])))
        c.execute("INSERT INTO valores VALUES (?,?,?,?)",(sim_id,"Clean Room Revised",m,float(revised[i])))

    conn.commit()

if pd.read_sql("SELECT * FROM simulacoes", conn).empty:
    criar_base()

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
# HEADER
# =========================
st.title("CLEAN ROOM - EXECUTIVE SIMULATOR")
st.caption("Todos os dados referem-se a unidades (pecas)")

sims = get_sims()
nomes = sims["nome"].tolist()

col1,col2,col3 = st.columns([3,1,1])

with col1:
    sim_sel = st.selectbox("Simulacao", nomes)

with col2:
    if st.button("+ Nova") and len(nomes) < 12:
        base_id = sims[sims["nome"]==sim_sel]["id"].values[0]

        c.execute("INSERT INTO simulacoes (nome) VALUES ('Nova')")
        new_id = c.lastrowid

        for _,r in get_valores(base_id).iterrows():
            c.execute("INSERT INTO valores VALUES (?,?,?,?)",
                      (new_id,r.tipo,r.mes,r.valor))

        for _,r in get_dias(base_id).iterrows():
            c.execute("INSERT INTO dias VALUES (?,?,?)",
                      (new_id,r.mes,r.valor))

        conn.commit()
        st.success("Simulação clonada")

with col3:
    if st.button("Excluir") and len(nomes) > 1:
        del_id = sims[sims["nome"]==sim_sel]["id"].values[0]
        c.execute("DELETE FROM simulacoes WHERE id=?", (del_id,))
        c.execute("DELETE FROM valores WHERE sim_id=?", (del_id,))
        c.execute("DELETE FROM dias WHERE sim_id=?", (del_id,))
        conn.commit()
        st.success("Simulação excluída")

sim_id = sims[sims["nome"]==sim_sel]["id"].values[0]

# =========================
# RENOMEAR
# =========================
novo_nome = st.text_input("Nome da simulacao", sim_sel)
if novo_nome != sim_sel:
    c.execute("UPDATE simulacoes SET nome=? WHERE id=?", (novo_nome, sim_id))
    conn.commit()

dados = get_valores(sim_id)
dias = get_dias(sim_id)

updated = False

# =========================
# DIAS UTEIS
# =========================
st.markdown("##### Dias uteis")

cols = st.columns(12)

for i,m in enumerate(MESES):
    val = float(dias[dias["mes"]==m]["valor"].values[0])

    novo = cols[i].number_input(m, value=val, step=0.1, format="%.1f", key=f"d_{m}")

    if novo != val:
        c.execute("UPDATE dias SET valor=? WHERE sim_id=? AND mes=?",(novo,sim_id,m))
        updated = True

# =========================
# VOLUMES
# =========================
st.markdown("##### Volumes")

for t in TIPOS:
    st.markdown(f"**{t}**")
    cols = st.columns(12)

    for i,m in enumerate(MESES):
        val = float(dados[(dados["tipo"]==t)&(dados["mes"]==m)]["valor"].values[0])

        novo = cols[i].number_input(m, value=val, step=100.0, format="%.0f", key=f"{t}_{m}")

        if novo != val:
            c.execute("UPDATE valores SET valor=? WHERE sim_id=? AND tipo=? AND mes=?",
                      (novo,sim_id,t,m))
            updated = True

if updated:
    conn.commit()

# =========================
# PRODUÇÃO DIÁRIA (CORRIGIDO)
# =========================
st.markdown("##### Produção diária")

for t in TIPOS:
    linha = []
    for m in MESES:
        v = float(dados[(dados["tipo"]==t)&(dados["mes"]==m)]["valor"].values[0])
        d = float(dias[dias["mes"]==m]["valor"].values[0])

        linha.append(round(v/d,2) if d > 0 else 0)

    st.write(f"{t}: {linha}")

# =========================
# KPI
# =========================
st.markdown("### Indicadores")

def total(tipo):
    return float(dados[dados["tipo"]==tipo]["valor"].sum())

k1,k2,k3 = st.columns(3)

k1.metric("Total Sales", f"{int(total('Sales Actual')):,}")
k2.metric("Total Produção", f"{int(total('Clean Room Revised')):,}")
k3.metric("Gap", f"{int(total('Clean Room Revised') - total('Sales Actual')):,}")

# =========================
# GRAFICO
# =========================
st.markdown("### Grafico")

fig = go.Figure()

for t,color in zip(TIPOS,["red","orange","green"]):
    df = dados[dados["tipo"]==t]

    fig.add_trace(go.Scatter(
        x=df["mes"],
        y=df["valor"],
        name=t,
        line=dict(width=3,color=color)
    ))

st.plotly_chart(fig, use_container_width=True)
