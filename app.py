import io
from datetime import datetime

import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(
    page_title="Casino Analytics | Estatística",
    page_icon="📊",
    layout="wide",
)

st.title("📊 Casino Analytics")
st.caption("Plataforma demonstrativa de análise descritiva de conjuntos de resultados.")
st.info(
    "Esta ferramenta descreve dados históricos. Frequências, sequências e intervalos "
    "não preveem resultados futuros nem indicam quando apostar."
)

REQUIRED = {"resultado"}
OPTIONAL = {"jogo", "rodada", "data_hora"}

def normalize_columns(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df.columns = [str(c).strip().lower() for c in df.columns]
    aliases = {
        "result": "resultado",
        "category": "resultado",
        "outcome": "resultado",
        "game": "jogo",
        "round": "rodada",
        "timestamp": "data_hora",
        "datetime": "data_hora",
        "date": "data_hora",
    }
    df = df.rename(columns={c: aliases.get(c, c) for c in df.columns})
    return df

def clean_data(df: pd.DataFrame, default_game: str) -> pd.DataFrame:
    df = normalize_columns(df)
    if "resultado" not in df.columns:
        raise ValueError("A planilha precisa ter uma coluna chamada 'resultado'.")
    if "jogo" not in df.columns:
        df["jogo"] = default_game
    if "rodada" not in df.columns:
        df["rodada"] = range(1, len(df) + 1)
    if "data_hora" not in df.columns:
        df["data_hora"] = pd.NaT

    df["jogo"] = df["jogo"].fillna(default_game).astype(str).str.strip()
    df["resultado"] = df["resultado"].astype(str).str.strip()
    df["rodada"] = df["rodada"].astype(str)
    df = df[(df["resultado"] != "") & (df["resultado"].str.lower() != "nan")]
    df["data_hora"] = pd.to_datetime(df["data_hora"], errors="coerce")
    return df[["jogo", "rodada", "data_hora", "resultado"]].reset_index(drop=True)

def frequency_table(data: pd.DataFrame) -> pd.DataFrame:
    out = (
        data["resultado"]
        .value_counts(dropna=False)
        .rename_axis("Resultado")
        .reset_index(name="Ocorrências")
    )
    out["Percentual"] = (out["Ocorrências"] / max(len(data), 1) * 100).round(2)
    return out

def longest_runs(values):
    if not values:
        return pd.DataFrame(columns=["Resultado", "Tamanho da sequência", "Início", "Fim"])
    rows = []
    start = 0
    current = values[0]
    for i in range(1, len(values) + 1):
        if i == len(values) or values[i] != current:
            rows.append({
                "Resultado": current,
                "Tamanho da sequência": i - start,
                "Início (posição)": start + 1,
                "Fim (posição)": i,
            })
            if i < len(values):
                start = i
                current = values[i]
    return pd.DataFrame(rows)

with st.sidebar:
    st.header("Entrada de dados")
    source = st.radio("Como deseja inserir?", ["Importar CSV", "Inserção manual"])
    game_name = st.text_input("Nome do conjunto/jogo", value="Conjunto 1")
    st.caption("Cada linha representa uma observação. Use apenas dados que você tenha direito de utilizar.")

uploaded_df = None
if source == "Importar CSV":
    file = st.file_uploader("Selecione um arquivo CSV", type=["csv"])
    if file is not None:
        try:
            raw = pd.read_csv(file)
            uploaded_df = clean_data(raw, game_name)
        except Exception as exc:
            st.error(f"Não foi possível ler o arquivo: {exc}")
else:
    manual = st.text_area(
        "Cole os resultados (um por linha ou separados por vírgula)",
        placeholder="vermelho\npreto\nvermelho\nbranco",
        height=180,
    )
    if manual.strip():
        items = [x.strip() for x in manual.replace(",", "\n").splitlines() if x.strip()]
        uploaded_df = clean_data(
            pd.DataFrame({"resultado": items, "jogo": game_name}),
            game_name,
        )

if uploaded_df is None or uploaded_df.empty:
    st.subheader("Comece adicionando seus dados")
    st.markdown(
        """
        **CSV mínimo**

        Crie um arquivo com uma coluna `resultado`:

        ```csv
        resultado
        vermelho
        preto
        vermelho
        branco
        ```

        Também são aceitas as colunas opcionais `jogo`, `rodada` e `data_hora`.
        """
    )
    st.stop()

games = sorted(uploaded_df["jogo"].dropna().unique().tolist())
selected_game = st.selectbox("Conjunto para analisar", games)
data = uploaded_df[uploaded_df["jogo"] == selected_game].copy()

if data.empty:
    st.warning("Não há observações para esse conjunto.")
    st.stop()

freq = frequency_table(data)
counts = freq["Ocorrências"].tolist()
n = len(data)
unique_count = data["resultado"].nunique()

c1, c2, c3 = st.columns(3)
c1.metric("Observações", f"{n:,}".replace(",", "."))
c2.metric("Categorias observadas", unique_count)
c3.metric("Categoria mais frequente", str(freq.iloc[0]["Resultado"]))

left, right = st.columns([1.15, 0.85])
with left:
    st.subheader("Frequência observada")
    fig = px.bar(
        freq,
        x="Resultado",
        y="Ocorrências",
        text="Percentual",
        labels={"Resultado": "Categoria", "Ocorrências": "Contagem"},
    )
    fig.update_traces(texttemplate="%{text:.2f}%", textposition="outside")
    fig.update_layout(showlegend=False, margin=dict(t=20, b=20))
    st.plotly_chart(fig, use_container_width=True)

with right:
    st.subheader("Distribuição percentual")
    pie = px.pie(freq, names="Resultado", values="Ocorrências", hole=0.45)
    pie.update_layout(margin=dict(t=20, b=20))
    st.plotly_chart(pie, use_container_width=True)

st.subheader("Tabela de frequências")
st.dataframe(freq, use_container_width=True, hide_index=True)

st.subheader("Sequências consecutivas")
runs = longest_runs(data["resultado"].tolist())
if not runs.empty:
    st.dataframe(
        runs.sort_values("Tamanho da sequência", ascending=False),
        use_container_width=True,
        hide_index=True,
    )
    st.caption("A tabela descreve sequências que já ocorreram; não estima o próximo resultado.")
else:
    st.write("Não há sequências para exibir.")

st.subheader("Histórico")
history = data.copy()
history["data_hora"] = history["data_hora"].dt.strftime("%Y-%m-%d %H:%M:%S")
st.dataframe(history, use_container_width=True, hide_index=True)

csv_bytes = data.to_csv(index=False).encode("utf-8-sig")
st.download_button(
    "Baixar dados deste conjunto (CSV)",
    data=csv_bytes,
    file_name="casino_analytics_dados.csv",
    mime="text/csv",
)

report = freq.to_csv(index=False).encode("utf-8-sig")
st.download_button(
    "Baixar relatório de frequências (CSV)",
    data=report,
    file_name="relatorio_frequencias.csv",
    mime="text/csv",
)

with st.expander("Metodologia e limitações"):
    st.markdown(
        """
        - Frequência observada é a contagem de cada categoria dividida pelo total de observações.
        - Sequência consecutiva é um agrupamento de categorias iguais em posições adjacentes.
        - Os cálculos são descritivos e dependem da qualidade e representatividade dos dados enviados.
        - Uma frequência histórica não demonstra que uma categoria esteja 'devida' ou seja mais provável na próxima rodada.
        - Não há integração com operadores, recomendação de apostas, previsão de resultados ou promessa de retorno.
        """
    )

st.caption(f"Casino Analytics MVP • atualizado em {datetime.now().strftime('%d/%m/%Y %H:%M')}")
