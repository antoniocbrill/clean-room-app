import streamlit as st
import pandas as pd
import plotly.graph_objects as go

st.set_page_config(layout="wide")

ARQ = "Dados Sala LImpa.csv"

MESES = ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"]

# =========================
# IMPORTAR CSV
# =========================
@st.cache_data
def carregar_dados():

    df = pd.read_csv(ARQ, sep=";", header=None)

    # DIAS ÚTEIS (linha 3 no arquivo)
    dias_raw = df.iloc[3,1:13].tolist()
    dias = [float(str(x).replace(",", ".")) for x in dias_raw]

    # SALES
    sales = df[df[1] == "SALES ACTUAL"].iloc[0,2:14].tolist()
    sales = [limpar(x) for x in sales]

    # PREVIOUS
    prev = df[df[1] == "CLEAN ROOM - PREVIOUS"].iloc[0,2:14].tolist()
    prev = [limpar(x) for x in prev]

    # REVISED
    rev = df[df[1] == "CLEAN ROOM - REVISED"].iloc[0,2:14].tolist()
    rev = [limpar(x) for x in rev]

    return dias, sales, prev, rev

def limpar(x):
    if pd.isna(x):
        return 0.0
    return float(str(x).strip().replace(",", "."))

dias, sales, prev, rev = carregar_dados()

# =========================
# HEADER
# =========================
st.title("CLEAN ROOM - EXECUTIVE SIMULATOR")
st.caption("Todos os dados referem-se a unidades (pecas)")

# =========================
# DIAS ÚTEIS
# =========================
st.markdown("### Dias úteis")

cols = st.columns(12)
for i in range(12):
    dias[i] = cols[i].number_input(
        MESES[i],
        value=float(dias[i]),
        step=0.1
    )

# =========================
# VOLUMES
# =========================
def linha_input(nome, valores):
    st.markdown(f"**{nome}**")
    cols = st.columns(12)
    for i in range(12):
        valores[i] = cols[i].number_input(
            MESES[i],
            value=float(valores[i]),
            step=100.0,
            format="%.0f"
        )
    return valores

st.markdown("### Volumes")

sales = linha_input("Sales Actual", sales)
prev = linha_input("Clean Room Previous", prev)
rev = linha_input("Clean Room Revised", rev)

# =========================
# PRODUÇÃO DIÁRIA
# =========================
st.markdown("### Produção diária")

def calc_diario(vol):
    return [round(float(vol[i]) / dias[i], 2) if dias[i] > 0 else 0 for i in range(12)]

st.write("Sales:", calc_diario(sales))
st.write("Previous:", calc_diario(prev))
st.write("Revised:", calc_diario(rev))

# =========================
# KPI
# =========================
st.markdown("### Indicadores")

def soma(v):
    return sum(v)

k1,k2,k3 = st.columns(3)

k1.metric("Total Sales", f"{int(soma(sales)):,}")
k2.metric("Total Produção", f"{int(soma(rev)):,}")
k3.metric("Gap", f"{int(soma(rev) - soma(sales)):,}")

# =========================
# GRÁFICO
# =========================
st.markdown("### Gráfico")

fig = go.Figure()

fig.add_trace(go.Scatter(x=MESES, y=sales, name="Sales", line=dict(color="red")))
fig.add_trace(go.Scatter(x=MESES, y=prev, name="Previous", line=dict(color="orange")))
fig.add_trace(go.Scatter(x=MESES, y=rev, name="Revised", line=dict(color="green")))

st.plotly_chart(fig, use_container_width=True)
