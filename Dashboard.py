import warnings
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from babel.dates import get_month_names

warnings.filterwarnings("ignore")

# ---------------------------------------------------------------------------
# Configuración general
# ---------------------------------------------------------------------------
st.set_page_config(page_title="Dashboard Pyme", page_icon="💰", layout="wide")
st.title("DASHBOARD PYME 💰")

URL = "https://raw.githubusercontent.com/OmarGomezDeveloper/Dashboard-Datos-Pyme/main/Datos-Pymes.xlsx"
NOMBRES_MESES = get_month_names("wide", locale="es")


# ---------------------------------------------------------------------------
# Funciones auxiliares
# ---------------------------------------------------------------------------
def formato_cop(valor, en_millones=False):
    if pd.isna(valor):
        return "$ 0"
    if en_millones:
        return f"$ {valor / 1_000_000:,.2f} M".replace(",", ".")
    return f"$ {valor:,.0f}".replace(",", ".")


def evaluar_eficiencia_operativa(valor):
    if pd.isna(valor):
        return "Sin dato"
    if valor < 20:
        return "🟢 Excelente"
    elif valor < 30:
        return "🟡 Buena"
    elif valor < 40:
        return "🟠 Riesgo"
    else:
        return "🔴 Crítica"


def evaluar_crecimiento(valor):
    if pd.isna(valor):
        return "Año base"
    elif valor > 15:
        return "🟢 Excelente"
    elif valor >= 10:
        return "🟢 Bueno"
    elif valor >= 5:
        return "🟡 Aceptable"
    elif valor >= 0:
        return "🟠 Bajo"
    else:
        return "🔴 Crítico"


def evaluar_costos(valor):
    if pd.isna(valor):
        return "Sin dato"
    if valor < 40:
        return "🟢 Excelente"
    elif valor < 60:
        return "🟡 Bueno"
    elif valor < 75:
        return "🟠 Riesgo"
    else:
        return "🔴 Crítico"


def texto_barra(row, en_millones=False):
    valor = formato_cop(row["Ingresos COP (sim.)"], en_millones=en_millones)
    crec = row["Crecimiento %"]

    if pd.isna(crec):
        return valor
    if crec >= 10:
        return f"{valor}<br>+{crec:.1f}% 🚀 Expansión"
    if crec >= 5:
        return f"{valor}<br>+{crec:.1f}% 📈 Crecimiento saludable"
    if crec >= 0:
        return f"{valor}<br>+{crec:.1f}% ⚠️ Crecimiento bajo"
    return f"{valor}<br>{crec:.1f}% 🔻 Decrecimiento"


@st.cache_data
def cargar_datos(url):
    finanzas = pd.read_excel(url, sheet_name="Finanzas")
    marketing = pd.read_excel(url, sheet_name="Marketing")

    finanzas["Mes_num"] = pd.to_datetime(
        finanzas["Mes"].astype(str).str.strip(), format="%B", errors="coerce"
    ).dt.month
    finanzas["Mes"] = finanzas["Mes_num"].map(NOMBRES_MESES).str.capitalize()

    for col in [
        "Ingresos COP (sim.)",
        "Gastos operativos COP (sim.)",
        "Costos directos COP (sim.)",
    ]:
        if col in finanzas.columns:
            finanzas[col] = (
                pd.to_numeric(
                    finanzas[col].astype(str).str.replace(",", "", regex=False),
                    errors="coerce",
                )
                .fillna(0)
            )

    return finanzas, marketing


# ---------------------------------------------------------------------------
# Carga de datos y barra lateral de filtros interactivos
# ---------------------------------------------------------------------------
datos_finanzas, datos_marketing = cargar_datos(URL)
finanzas_base = datos_finanzas[datos_finanzas["Año"].between(2023, 2025)].copy()

st.sidebar.header("🎛️ Filtros Interactivos")

años_disponibles = sorted(finanzas_base["Año"].dropna().unique().tolist())
años_seleccionados = st.sidebar.multiselect(
    "Selecciona los años:",
    options=años_disponibles,
    default=años_disponibles,
)

meses_ordenados = (
    finanzas_base[["Mes_num", "Mes"]]
    .dropna()
    .drop_duplicates()
    .sort_values("Mes_num")["Mes"]
    .tolist()
)
meses_seleccionados = st.sidebar.multiselect(
    "Selecciona los meses:",
    options=meses_ordenados,
    default=meses_ordenados,
)

escala_vista = st.sidebar.radio(
    "Escala de visualización:",
    options=["Pesos completos (COP)", "Millones (M COP)"],
    index=0,
)
en_millones = escala_vista == "Millones (M COP)"
divisor = 1_000_000 if en_millones else 1
sufijo_moneda = "M COP" if en_millones else "COP"
formato_num_col = "$ %.2f M" if en_millones else "$ %d"

if not años_seleccionados or not meses_seleccionados:
    st.warning("⚠️ Selecciona al menos un año y un mes en el panel lateral.")
    st.stop()

finanzas_filtro = finanzas_base[
    (finanzas_base["Año"].isin(años_seleccionados))
    & (finanzas_base["Mes"].isin(meses_seleccionados))
].copy()

# ---------------------------------------------------------------------------
# Preparación de tablas dinámicas
# ---------------------------------------------------------------------------
tb_ingreso_año = (
    finanzas_filtro.groupby("Año", as_index=False)["Ingresos COP (sim.)"]
    .sum()
    .sort_values("Año")
)

tb_gastos_año = (
    finanzas_filtro.groupby("Año", as_index=False)["Gastos operativos COP (sim.)"]
    .sum()
    .sort_values("Año")
)

facturacion_mensual = (
    finanzas_filtro.groupby(["Año", "Mes_num", "Mes"], as_index=False)["Ingresos COP (sim.)"]
    .sum()
    .sort_values(["Año", "Mes_num"])
)
facturacion_mensual["Año"] = facturacion_mensual["Año"].astype(str)

tb_eficiencia_operativa = (
    finanzas_filtro.groupby("Año", as_index=False)
    .agg({
        "Ingresos COP (sim.)": "sum",
        "Gastos operativos COP (sim.)": "sum",
    })
    .sort_values("Año")
)
tb_eficiencia_operativa["Participación Gastos (%)"] = (
    (
        tb_eficiencia_operativa["Gastos operativos COP (sim.)"]
        / tb_eficiencia_operativa["Ingresos COP (sim.)"].replace(0, pd.NA)
        * 100
    )
    .astype(float)
    .round(2)
)
tb_eficiencia_operativa["Estado"] = tb_eficiencia_operativa["Participación Gastos (%)"].apply(
    evaluar_eficiencia_operativa
)

tb_crecimiento = tb_ingreso_año.copy()
tb_crecimiento["Crecimiento (%)"] = (
    tb_crecimiento["Ingresos COP (sim.)"].pct_change().mul(100).round(2)
)
tb_crecimiento["Estado"] = tb_crecimiento["Crecimiento (%)"].apply(evaluar_crecimiento)

tb_costos = (
    finanzas_filtro.groupby("Año", as_index=False)
    .agg({
        "Ingresos COP (sim.)": "sum",
        "Costos directos COP (sim.)": "sum",
    })
    .sort_values("Año")
)
tb_costos["Margen Bruto COP"] = (
    tb_costos["Ingresos COP (sim.)"] - tb_costos["Costos directos COP (sim.)"]
)
tb_costos["Participación Costos (%)"] = (
    (
        tb_costos["Costos directos COP (sim.)"]
        / tb_costos["Ingresos COP (sim.)"].replace(0, pd.NA)
        * 100
    )
    .astype(float)
    .round(2)
)
tb_costos["Estado"] = tb_costos["Participación Costos (%)"].apply(evaluar_costos)

# ---------------------------------------------------------------------------
# Interfaz por pestañas
# ---------------------------------------------------------------------------
tab1, tab2 = st.tabs(["💰 Finanzas", "📢 Marketing"])

with tab1:
    total_ingresos = finanzas_filtro["Ingresos COP (sim.)"].sum()
    total_gastos = finanzas_filtro["Gastos operativos COP (sim.)"].sum()
    total_costos = finanzas_filtro["Costos directos COP (sim.)"].sum()
    utilidad_operativa = total_ingresos - total_gastos - total_costos
    margen_neto = (utilidad_operativa / total_ingresos * 100) if total_ingresos > 0 else 0

    kpi1, kpi2, kpi3, kpi4 = st.columns(4)
    kpi1.metric("Ingresos Totales", formato_cop(total_ingresos, en_millones))
    kpi2.metric("Costos Directos", formato_cop(total_costos, en_millones))
    kpi3.metric("Gastos Operativos", formato_cop(total_gastos, en_millones))
    kpi4.metric(
        "Utilidad Operativa",
        formato_cop(utilidad_operativa, en_millones),
        delta=f"{margen_neto:.1f}% margen",
    )

    st.divider()

    # Fila 1: Ingresos y Gastos por Año
    fila1_col1, fila1_col2 = st.columns(2)

    with fila1_col1:
        st.subheader("Ingresos por Año")
        df_ing_vista = tb_ingreso_año.copy()
        df_ing_vista["Ingresos COP (sim.)"] = df_ing_vista["Ingresos COP (sim.)"] / divisor
        st.dataframe(
            df_ing_vista,
            use_container_width=True,
            hide_index=True,
            column_config={
                "Año": st.column_config.NumberColumn("Año", format="%d"),
                "Ingresos COP (sim.)": st.column_config.NumberColumn(
                    f"Ingresos ({sufijo_moneda})", format=formato_num_col
                ),
            },
        )

    with fila1_col2:
        st.subheader("Gastos por Año")
        df_gas_vista = tb_gastos_año.copy()
        df_gas_vista["Gastos operativos COP (sim.)"] = (
            df_gas_vista["Gastos operativos COP (sim.)"] / divisor
        )
        st.dataframe(
            df_gas_vista,
            use_container_width=True,
            hide_index=True,
            column_config={
                "Año": st.column_config.NumberColumn("Año", format="%d"),
                "Gastos operativos COP (sim.)": st.column_config.NumberColumn(
                    f"Gastos ({sufijo_moneda})", format=formato_num_col
                ),
            },
        )

    st.divider()

    # Fila 2: Eficiencia Operativa y Crecimiento Anual
    fila2_col1, fila2_col2 = st.columns(2)

    with fila2_col1:
        st.subheader("Eficiencia Operativa")
        df_efi_vista = tb_eficiencia_operativa.copy()
        df_efi_vista["Ingresos COP (sim.)"] = df_efi_vista["Ingresos COP (sim.)"] / divisor
        df_efi_vista["Gastos operativos COP (sim.)"] = (
            df_efi_vista["Gastos operativos COP (sim.)"] / divisor
        )
        st.dataframe(
            df_efi_vista,
            use_container_width=True,
            hide_index=True,
            column_config={
                "Año": st.column_config.NumberColumn("Año", format="%d"),
                "Ingresos COP (sim.)": st.column_config.NumberColumn(
                    f"Ingresos ({sufijo_moneda})", format=formato_num_col
                ),
                "Gastos operativos COP (sim.)": st.column_config.NumberColumn(
                    f"Gastos ({sufijo_moneda})", format=formato_num_col
                ),
                "Participación Gastos (%)": st.column_config.NumberColumn(
                    "Part. Gastos", format="%.2f%%"
                ),
                "Estado": st.column_config.TextColumn("Estado"),
            },
        )

    with fila2_col2:
        st.subheader("Crecimiento Anual")
        df_cre_vista = tb_crecimiento.copy()
        df_cre_vista["Ingresos COP (sim.)"] = df_cre_vista["Ingresos COP (sim.)"] / divisor
        st.dataframe(
            df_cre_vista,
            use_container_width=True,
            hide_index=True,
            column_config={
                "Año": st.column_config.NumberColumn("Año", format="%d"),
                "Ingresos COP (sim.)": st.column_config.NumberColumn(
                    f"Ingresos ({sufijo_moneda})", format=formato_num_col
                ),
                "Crecimiento (%)": st.column_config.NumberColumn(
                    "Crecimiento", format="%.2f%%"
                ),
                "Estado": st.column_config.TextColumn("Estado"),
            },
        )

    st.divider()

    # Gráfico 1: Ingresos por Año
    col_titulo_g1, col_ctrl_g1 = st.columns([3, 1])
    with col_titulo_g1:
        st.subheader("Ganancias / Ingresos por Año")
    with col_ctrl_g1:
        tipo_grafico_anual = st.selectbox(
            "Visualización:",
            ["Barras", "Área"],
            key="tipo_g1",
            label_visibility="collapsed",
        )

    tb_grafico = tb_ingreso_año.copy()
    tb_grafico["Crecimiento %"] = tb_grafico["Ingresos COP (sim.)"].pct_change() * 100
    tb_grafico["Texto"] = tb_grafico.apply(
        lambda r: texto_barra(r, en_millones=en_millones), axis=1
    )
    tb_grafico["Valor_Escalado"] = tb_grafico["Ingresos COP (sim.)"] / divisor
    tb_grafico["Año"] = tb_grafico["Año"].astype(str)

    hover_anual = f"<b>Año %{{x}}</b><br>Ingresos: $%{{y:,.2f}} {sufijo_moneda}<extra></extra>"

    if tipo_grafico_anual == "Barras":
        fig_ingreso_anual = px.bar(
            tb_grafico,
            x="Año",
            y="Valor_Escalado",
            color="Año",
            text="Texto",
            title=f"Ingresos por Año ({sufijo_moneda})",
            color_discrete_sequence=["#0B3D2E", "#147A4A", "#2ECC71"],
            template="plotly_white",
        )
        fig_ingreso_anual.update_traces(
            textposition="outside",
            textfont_size=12,
            width=0.55,
            hovertemplate=hover_anual,
        )
    else:
        fig_ingreso_anual = px.area(
            tb_grafico,
            x="Año",
            y="Valor_Escalado",
            markers=True,
            title=f"Tendencia de Ingresos por Año ({sufijo_moneda})",
            color_discrete_sequence=["#147A4A"],
            template="plotly_white",
        )
        fig_ingreso_anual.update_traces(hovertemplate=hover_anual)

    fig_ingreso_anual.update_layout(
        showlegend=False,
        title_x=0.5,
        xaxis_title="Año",
        yaxis_title=f"Ingresos ({sufijo_moneda})",
        yaxis_tickformat=",.2f" if en_millones else ",.0f",
        yaxis_range=[0, tb_grafico["Valor_Escalado"].max() * 1.32],
        height=480,
    )
    st.plotly_chart(fig_ingreso_anual, use_container_width=True)

    st.divider()

    # Gráfico 2: Facturación Mensual
    st.subheader("Facturación Mensual")
    fila3_col1, fila3_col2 = st.columns([1, 2.3])

    with fila3_col1:
        df_mensual_vista = facturacion_mensual[["Año", "Mes", "Ingresos COP (sim.)"]].copy()
        df_mensual_vista["Ingresos COP (sim.)"] = df_mensual_vista["Ingresos COP (sim.)"] / divisor
        st.dataframe(
            df_mensual_vista,
            use_container_width=True,
            hide_index=True,
            height=460,
            column_config={
                "Año": st.column_config.TextColumn("Año"),
                "Mes": st.column_config.TextColumn("Mes"),
                "Ingresos COP (sim.)": st.column_config.NumberColumn(
                    f"Ingresos ({sufijo_moneda})", format=formato_num_col
                ),
            },
        )

    with fila3_col2:
        df_line_plot = facturacion_mensual.copy()
        df_line_plot["Valor_Escalado"] = df_line_plot["Ingresos COP (sim.)"] / divisor

        fig_facturacion_mensual = px.line(
            df_line_plot,
            x="Mes",
            y="Valor_Escalado",
            markers=True,
            color="Año",
            line_dash="Año",
            title=f"Facturación Mensual Comparativa ({sufijo_moneda})",
            template="plotly_white",
        )
        fig_facturacion_mensual.update_traces(
            hovertemplate=f"$%{{y:,.2f}} {sufijo_moneda}"
        )
        fig_facturacion_mensual.update_layout(
            hovermode="x unified",
            yaxis_title=f"Ingresos ({sufijo_moneda})",
            xaxis_title="Mes",
            legend_title="Año (clic para ocultar)",
            xaxis=dict(rangeslider=dict(visible=True, thickness=0.06)),
            height=460,
        )
        st.plotly_chart(fig_facturacion_mensual, use_container_width=True)

    st.divider()

    # Gráfico 3: Ingresos vs Costos Directos
    col_titulo_g3, col_ctrl_g3 = st.columns([2.5, 1.5])
    with col_titulo_g3:
        st.subheader("Ingresos vs Costos Directos")
    with col_ctrl_g3:
        modo_costos = st.radio(
            "Modo de comparación:",
            ["Agrupado", "Apilado", "Con Línea de Margen"],
            horizontal=True,
            key="modo_g3",
            label_visibility="collapsed",
        )

    tb_costos_plot = tb_costos.copy()
    tb_costos_plot["Año"] = tb_costos_plot["Año"].astype(str)
    tb_costos_plot["Ingresos_Esc"] = tb_costos_plot["Ingresos COP (sim.)"] / divisor
    tb_costos_plot["Costos_Esc"] = tb_costos_plot["Costos directos COP (sim.)"] / divisor
    tb_costos_plot["Margen_Esc"] = tb_costos_plot["Margen Bruto COP"] / divisor

    fig_costos = go.Figure()
    fig_costos.add_trace(
        go.Bar(
            x=tb_costos_plot["Año"],
            y=tb_costos_plot["Ingresos_Esc"],
            name="Ingresos",
            marker_color="#2ECC71",
            hovertemplate=f"<b>Año %{{x}}</b><br>Ingresos: $%{{y:,.2f}} {sufijo_moneda}<extra></extra>",
        )
    )
    fig_costos.add_trace(
        go.Bar(
            x=tb_costos_plot["Año"],
            y=tb_costos_plot["Costos_Esc"],
            name="Costos Directos",
            marker_color="#E74C3C",
            hovertemplate=f"<b>Año %{{x}}</b><br>Costos: $%{{y:,.2f}} {sufijo_moneda}<extra></extra>",
        )
    )

    if modo_costos == "Con Línea de Margen":
        fig_costos.add_trace(
            go.Scatter(
                x=tb_costos_plot["Año"],
                y=tb_costos_plot["Margen_Esc"],
                name="Margen Bruto",
                mode="lines+markers+text",
                text=[formato_cop(v, en_millones) for v in tb_costos_plot["Margen Bruto COP"]],
                textposition="top center",
                line=dict(color="#1B4F72", width=3),
                marker=dict(size=10),
                hovertemplate=f"<b>Año %{{x}}</b><br>Margen Bruto: $%{{y:,.2f}} {sufijo_moneda}<extra></extra>",
            )
        )

    fig_costos.update_layout(
        barmode="stack" if modo_costos == "Apilado" else "group",
        title=f"Ingresos vs Costos Directos ({sufijo_moneda})",
        xaxis_title="Año",
        yaxis_title=sufijo_moneda,
        hovermode="x unified",
        template="plotly_white",
        height=440,
    )
    st.plotly_chart(fig_costos, use_container_width=True)

    df_costos_vista = tb_costos.copy()
    df_costos_vista["Ingresos COP (sim.)"] = df_costos_vista["Ingresos COP (sim.)"] / divisor
    df_costos_vista["Costos directos COP (sim.)"] = (
        df_costos_vista["Costos directos COP (sim.)"] / divisor
    )
    df_costos_vista["Margen Bruto COP"] = df_costos_vista["Margen Bruto COP"] / divisor

    st.dataframe(
        df_costos_vista,
        use_container_width=True,
        hide_index=True,
        column_config={
            "Año": st.column_config.NumberColumn("Año", format="%d"),
            "Ingresos COP (sim.)": st.column_config.NumberColumn(
                f"Ingresos ({sufijo_moneda})", format=formato_num_col
            ),
            "Costos directos COP (sim.)": st.column_config.NumberColumn(
                f"Costos Directos ({sufijo_moneda})", format=formato_num_col
            ),
            "Margen Bruto COP": st.column_config.NumberColumn(
                f"Margen Bruto ({sufijo_moneda})", format=formato_num_col
            ),
            "Participación Costos (%)": st.column_config.NumberColumn(
                "Part. Costos", format="%.2f%%"
            ),
            "Estado": st.column_config.TextColumn("Estado"),
        },
    )

    st.divider()

    # Gráfico 4: Mapa de calor de ventas
    st.subheader("Mapa de calor de ventas")
    orden_meses_activos = [m for m in meses_ordenados if m in meses_seleccionados]
    tabla_heatmap = (
        finanzas_filtro.pivot_table(
            values="Ingresos COP (sim.)",
            index="Mes",
            columns="Año",
            aggfunc="sum",
        ).reindex(orden_meses_activos)
        / divisor
    )
    tabla_heatmap.columns = tabla_heatmap.columns.astype(str)

    fig_heat = px.imshow(
        tabla_heatmap,
        text_auto=".2f" if en_millones else ".0f",
        color_continuous_scale="Greens",
        aspect="auto",
        title=f"Ventas por Mes y Año ({sufijo_moneda})",
    )
    fig_heat.update_traces(
        hovertemplate=(
            "<b>Mes:</b> %{y}<br><b>Año:</b> %{x}<br>"
            f"<b>Ventas:</b> $%{{z:,.2f}} {sufijo_moneda}<extra></extra>"
        )
    )
    fig_heat.update_layout(xaxis_title="Año", yaxis_title="Mes", height=480)
    st.plotly_chart(fig_heat, use_container_width=True)

with tab2:
    st.metric("Cantidad de registros", datos_marketing.shape[0])
    st.dataframe(datos_marketing, use_container_width=True, hide_index=True)

    st.subheader("Resumen Marketing")
    st.write(datos_marketing.columns.tolist())


