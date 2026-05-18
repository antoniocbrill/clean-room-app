import streamlit as st
import pandas as pd
import sqlite3
import plotly.graph_objects as go

# =========================
# CONFIG
# =========================
st.set_page_config(layout="wide")

MESES = ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"]
TIPOS = ["Sales Actual", "Clean Room Previous", "Clean Room Revised"]

# =========================
# BANCO SQLITE
# =========================
conn = sqlite3.connect("db.db", check_same_thread=False)
c = conn.cursor()

c.execute("""
CREATE TABLE IF NOT EXISTS dados (
    tipo TEXT,
    mes TEXT,
    valor REAL
)
""")

conn.commit()

# =========================
# HEADER
# =========================
st.title("CLEAN ROOM - EXECUTIVE SIMULATOR")
st.caption("Todos os dados em unidades (pecas)")

# =========================
# INICIALIZA DADOS SE VAZIO
# =========================
df_check = pd.read_sql("SELECT * FROM dados", conn)

if df_check.empty:
    for tipo in TIPOS:
        for mes in MESES:
            c.execute("INSERT INTO dados VALUES (?, ?, ?)", (tipo, mes, 0))
    conn.commit()

# =========================
# CARREGAR DADOS
# =========================
dados = pd.read_sql("SELECT * FROM dados", conn)

# =========================
# INPUT DADOS
# =========================
st.markdown("### Entrada de Dados")

for tipo in TIPOS:
    st.markdown(f"**{tipo}**")
    cols = st.columns(12)

    for i, mes in enumerate(MESES):
        valor_atual = dados[
            (dados["tipo"] == tipo) & (dados["mes"] == mes)
        ]["valor"].values[0]

        novo_valor = cols[i].number_input(
            mes,
            value=float(valor_atual),
            step=1.0,
            key=f"{tipo}_{mes}"
        )

        if novo_valor != valor_atual:
            c.execute("""
                UPDATE dados
                SET valor = ?
                WHERE tipo = ? AND mes = ?
            """, (novo_valor, tipo, mes))
            conn.commit()

# =========================
# KPI
# =========================
st.markdown("### Indicadores")

def total(tipo):
    return dados[dados["tipo"] == tipo]["valor"].sum()

k1, k2, k3 = st.columns(3)

k1.metric("Total Sales", int(total("Sales Actual")))
k2.metric("Total Produção", int(total("Clean Room Revised")))
k3.metric("Gap", int(total("Clean Room Revised") - total("Sales Actual")))

# =========================
# GRAFICO
# =========================
st.markdown("### Grafico")

fig = go.Figure()

cores = {
    "Sales Actual": "red",
    "Clean Room Previous": "orange",
    "Clean Room Revised": "green"
}

for tipo in TIPOS:
    df_tipo = dados[dados["tipo"] == tipo]
    fig.add_trace(go.Scatter(
        x=df_tipo["mes"],
        y=df_tipo["valor"],
        name=tipo,
        mode="lines+markers",
        line=dict(width=3, color=cores[tipo])
    ))

fig.update_layout(height=500)

st.plotly_chart(fig, use_container_width=True)
