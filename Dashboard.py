from numpy import size
import pandas as pd
import plotly.express as px
import streamlit as st
from bs4 import BeautifulSoup
import plotly.express as px
import requests
import warnings
import pandas as pd
import streamlit as st
from babel.dates import get_month_names

warnings.filterwarnings('ignore')

##Funcionaes

nombres_meses = get_month_names('wide', locale='es')


st.set_page_config(page_title="Dashboard Pyme", page_icon="💰", layout="wide")
st.title("DASHBOARD PYME 💰")

URL = "https://raw.githubusercontent.com/OmarGomezDeveloper/Dashboard-Datos-Pyme/main/Datos-Pymes.xlsx"
response = requests.get(URL)
soup = BeautifulSoup(response.content, 'html.parser')





datos_finanzas = pd.read_excel(URL, sheet_name="Finanzas")
datos_marketing = pd.read_excel(URL, sheet_name="Marketing")
datos_finanzas['Mes_num'] = pd.to_datetime(datos_finanzas['Mes'].astype(str).str.strip(), format='%B').dt.month
datos_finanzas['Mes'] = datos_finanzas['Mes_num'].map(nombres_meses).str.capitalize()


tab1, tab2 = st.tabs(["💰 Finanzas", "📢 Marketing"])


datos_finanzas['Ingresos COP (sim.)'] = (
    datos_finanzas['Ingresos COP (sim.)']
    .fillna(0)
)

datos_finanzas['Gastos operativos COP (sim.)'] = (
    datos_finanzas['Gastos operativos COP (sim.)']
    .fillna(0)
)


###
#with tab1:

    
    #datos_finanzas['Ingresos COP (sim.)'] = pd.to_numeric(datos_finanzas['Ingresos COP (sim.)'].astype(str).str.replace(",", ""), errors='coerce')
    #st.metric('Ingresos por Año', float(datos_finanzas.groupby('Año')['Ingresos COP (sim.)'].sum()))
    #st.dataframe(datos_finanzas)

    #st.subheader("Ingresos por año")
###

with tab1:

    col1, col2 = st.columns(2)

    with col1 :
        datos_finanzas['Ingresos COP (sim.)'] = pd.to_numeric(datos_finanzas['Ingresos COP (sim.)'].astype(str).str.replace(",", "", regex=False), errors='coerce')
    
        #Ingresos Operativos
        st.subheader("Ingresos por Año")
        tb_ingreso_año = datos_finanzas[datos_finanzas['Año'].between(2023,2025)].groupby('Año')['Ingresos COP (sim.)'].sum().reset_index()
        st.dataframe(tb_ingreso_año.style.format({"Ingresos COP (sim.)": lambda x: f"$ {x:,.0f}".replace(",", ".")}))

        #Gastos Operativos
        st.subheader("Gastos por Año")
        datos_finanzas['Gastos operativos COP (sim.)'] = pd.to_numeric(datos_finanzas['Gastos operativos COP (sim.)'].astype(str).str.replace(",", "", regex=False), errors='coerce')
        #Tabla Gastos Discriminada por Años
        tb_gastos_año = datos_finanzas[datos_finanzas["Año"].between(2023, 2025)].groupby('Año')['Gastos operativos COP (sim.)'].sum().reset_index()
        st.dataframe(tb_gastos_año.style.format({"Gastos operativos COP (sim.)": lambda x: f"$ {x:,.0f}".replace(",", ".")}))


        #creacion features
        #facturacion por mes de manera organizada
        facturacion_mensual = (datos_finanzas.groupby(['Año', 'Mes_num', 'Mes'])['Ingresos COP (sim.)'].sum().reset_index().sort_values(['Año', 'Mes_num']))

        facturacion_mensual['Año']=facturacion_mensual['Año'].astype(str)
            
            #Graficos
        fig_facturacion_mensual = px.line(facturacion_mensual, x='Mes', y='Ingresos COP (sim.)', markers=True,
                                        range_y=(0,facturacion_mensual['Ingresos COP (sim.)'].max()),color='Año', 
                                        line_dash='Año', title='Facturación Mensual por Año')
        
        fig_facturacion_mensual.update_layout(yaxis_title='Ingresos COP (sim.)', xaxis_title='Mes', legend_title='Año')

        #Grafico de Barros Ganancias y Perdidas por Año
        # Grafico de Barras
    st.subheader("Ganancias por Año")

    tb_grafico = tb_ingreso_año.copy()
    tb_grafico = tb_grafico.sort_values('Año')
    tb_grafico['Crecimiento %'] = tb_grafico['Ingresos COP (sim.)'].pct_change() * 100

    def texto_barra(row):
        valor = f"$ {row['Ingresos COP (sim.)']:,.0f}".replace(",", ".")

        if pd.isna(row['Crecimiento %']):
            return valor

        # Crecimiento alto
        if row['Crecimiento %'] >= 10:
            return f"{valor}<br>+{row['Crecimiento %']:.1f}% 🚀 Expansión"

        # Crecimiento moderado
        if row['Crecimiento %'] >= 5:
            return f"{valor}<br>+{row['Crecimiento %']:.1f}% 📈 Crecimiento saludable"

        # Estancamiento
        if row['Crecimiento %'] >= 0:
            return f"{valor}<br>+{row['Crecimiento %']:.1f}% ⚠️ Crecimiento bajo"

        # Decrecimiento
        return f"{valor}<br>{row['Crecimiento %']:.1f}% 🔻 Decrecimiento"

    tb_grafico['Texto'] = tb_grafico.apply(texto_barra, axis=1)
    tb_grafico['Año'] = tb_grafico['Año'].astype(str)

    fig_ingreso_mensual = px.bar(tb_grafico, x='Año', y='Ingresos COP (sim.)', color='Año', text='Texto',
                                title="Ingresos por Año",
                                color_discrete_sequence=['#0B3D2E', '#147A4A', '#2ECC71'],
                                template='plotly_white')

    fig_ingreso_mensual.update_traces(textposition='outside', textfont_size=12, width=0.55)
    fig_ingreso_mensual.update_layout(showlegend=False, title_x=0.5, xaxis_title='Año', yaxis_title='Ingresos COP',
                                    yaxis_tickformat=',.0f', yaxis_range=[0, tb_grafico['Ingresos COP (sim.)'].max()*1.30], height=480)
    st.plotly_chart(fig_ingreso_mensual, width='stretch')
        
    st.dataframe(
    facturacion_mensual.style.format({
        "Ingresos COP (sim.)": lambda x: f"$ {x:,.0f}".replace(",", ".")
    })
)
    
    st.plotly_chart(fig_facturacion_mensual, use_container_width=True)


        

        

    
    st.write(datos_finanzas.columns.tolist())

with tab2:
    # IGUAL QUE EN LA FOTO pero para Marketing
    # Cambia 'Presupuesto' por la columna real que tengas en Marketing
    st.metric('Cantidad de registros', datos_marketing.shape[0])
    st.dataframe(datos_marketing)

    # LO NUEVO QUE QUIERES HACER CON LOS DATOS:
    st.subheader("Lo nuevo - Resumen Marketing")
    st.write(datos_marketing.columns.tolist())

    