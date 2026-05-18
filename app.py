import streamlit as st
import pandas as pd
import sqlite3
import plotly.graph_objects as go

st.set_page_config(layout="wide")

# =========================
# CONFIG
# =========================
MESES = ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"]
TIPOS = ["Sales Actual", "Clean Room Previous", "Clean Room Revised"]

# =========================
# BANCO
# =========================
conn = sqlite3.connect("db.db", check_same_thread=False)
c = conn.cursor()

c.execute("""CREATE TABLE IF NOT EXISTS simulacoes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nome TEXT
)""")

c.execute("""CREATE TABLE IF NOT EXISTS valores (
    sim_id INTEGER,
    tipo TEXT,
    mes TEXT,
    valor REAL
)""")

c.execute("""CREATE TABLE IF NOT EXISTS dias (
    sim_id INTEGER,
    mes TEXT,
    valor REAL
)""")

conn.commit()

# =========================
# INIT
# =========================
def criar_base():
    c.execute("INSERT INTO simulacoes (nome) VALUES ('Base')")
    sim_id = c.lastrowid

    for m in MESES:
        c.execute("INSERT INTO dias VALUES (?,?,?)",(sim_id,m,20.0))

    for t in TIPOS:
        for m in MESES:
            c.execute("INSERT INTO valores VALUES (?,?,?,?)",(sim_id,t,m,0))
    conn.commit()

if pd.read_sql("SELECT * FROM simulacoes", conn).empty:
    criar_base()

# =========================
# FUNCOES
# =========================
def get_sims():
    return pd.read_sql("SELECT * FROM simulacoes", conn)

def get_valores(id):
    return pd.read_sql(f"SELECT * FROM valores WHERE sim_id={id}", conn)

def get_dias(id):
    return pd.read_sql(f"SELECT * FROM dias WHERE sim_id={id}", conn)

# =========================
# HEADER
# =========================
st.title("CLEAN ROOM - EXECUTIVE SIMULATOR")
st.caption("Todos os dados referem-se a unidades (pecas)")

sims = get_sims()
nomes = sims["nome"].tolist()

# =========================
# SELECAO + ACOES
# =========================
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
        st.success("Simulacao criada. Atualize a página")

with col3:
    if st.button("Excluir") and len(nomes) > 1:
        del_id = sims[sims["nome"]==sim_sel]["id"].values[0]
        c.execute("DELETE FROM simulacoes WHERE id=?", (del_id,))
        c.execute("DELETE FROM valores WHERE sim_id=?", (del_id,))
        c.execute("DELETE FROM dias WHERE sim_id=?", (del_id,))
        conn.commit()
        st.success("Simulacao excluida. Atualize a página")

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
st.markdown("##### Dias uteis (editavel)")

cols = st.columns(12)
for i,m in enumerate(MESES):
    val = dias[dias["mes"]==m]["valor"].values[0]

    novo = cols[i].number_input(
        m,
        value=float(val),
        step=0.1,
        format="%.1f",
        key=f"dias_{m}"
    )

    if novo != val:
        c.execute("UPDATE dias SET valor=? WHERE sim_id=? AND mes=?",
                  (novo,sim_id,m))
        updated = True

# =========================
# DADOS
# =========================
st.markdown("##### Volume (pecas)")

for t in TIPOS:
    st.markdown(f"**{t}**")
    cols = st.columns(12)

    for i,m in enumerate(MESES):
        val = dados[
            (dados["tipo"]==t) & (dados["mes"]==m)
        ]["valor"].values[0]

        novo = cols[i].number_input(
            m,
            value=float(val),
            step=100,
            format="%.0f",
            key=f"{t}_{m}"
        )

        if novo != val:
            c.execute("""UPDATE valores SET valor=?
                         WHERE sim_id=? AND tipo=? AND mes=?""",
                         (novo,sim_id,t,m))
            updated = True

# =========================
# PRODUCAO DIARIA
# =========================
st.markdown("##### Producao diaria")

for t in TIPOS:
    linha = []
    for m in MESES:
        v = dados[(dados["tipo"]==t)&(dados["mes"]==m)]["valor"].values[0]
        d = dias[dias["mes"]==m]["valor"].values[0]

        linha.append(round(v/d,2) if d>0 else 0)

    st.write(t, linha)

# =========================
# COMMIT UNICO (IMPORTANTE)
# =========================
if updated:
    conn.commit()

# =========================
# KPI
# =========================
st.markdown("### Indicadores")

def total(tipo):
    return dados[dados["tipo"]==tipo]["valor"].sum()

k1,k2,k3 = st.columns(3)

k1.metric("Total Sales", f"{int(total('Sales Actual')):,}")
k2.metric("Total Produção", f"{int(total('Clean Room Revised')):,}")
k3.metric("Gap", f"{int(total('Clean Room Revised') - total('Sales Actual')):,}")

# =========================
# SELECAO GRAFICO
# =========================
st.markdown("### Selecionar series")

selecionados = []
for t in TIPOS:
    if st.checkbox(t, True):
        selecionados.append(t)

# =========================
# GRAFICO
# =========================
st.markdown("### Grafico")

fig = go.Figure()

cores = {
    "Sales Actual":"red",
    "Clean Room Previous":"orange",
    "Clean Room Revised":"green"
}

for t in selecionados:
    df = dados[dados["tipo"]==t]
    fig.add_trace(go.Scatter(
        x=df["mes"],
        y=df["valor"],
        name=t,
        line=dict(width=3,color=cores[t])
    ))

st.plotly_chart(fig, use_container_width=True)

# =========================
# COMPARACAO
# =========================
st.markdown("### Comparacao de simulacoes")

sim2 = st.selectbox("Comparar com", nomes)

if sim2 != sim_sel:
    id2 = sims[sims["nome"]==sim2]["id"].values[0]
    dados2 = get_valores(id2)

    total2 = dados2[dados2["tipo"]=="Clean Room Revised"]["valor"].sum()

    st.write("Diferenca de producao:",
             int(total("Clean Room Revised") - total2))
