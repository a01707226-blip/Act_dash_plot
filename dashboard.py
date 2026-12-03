"""Dashboard Marvel vs. DC (Dash + Plotly). Requiere db.csv en la misma carpeta."""


from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import plotly.io as pio
from dash import Dash, Input, Output, dcc, html

pio.templates.default = "plotly_white"


# ---------- Datos ----------
ruta = Path(__file__).with_name("db.csv")
df = pd.read_csv(ruta, encoding="latin-1")
df = df.drop(columns="Unnamed: 0")
df.columns = df.columns.str.replace("\xa0", " ")   # "Gross USA" trae un espacio invisible
df["Original Title"] = df["Original Title"].str.strip().replace(
    {"Captain Marve": "Captain Marvel", "Thor:Ragnarok": "Thor: Ragnarok"})
for col in ["Minutes", "Budget"]:
    df[col] = pd.to_numeric(df[col].str.strip())

# Montos en millones de dólares
df["Presupuesto"] = df["Budget"] / 1e6
df["Taquilla"] = df["Gross Worldwide"] / 1e6
df["Estreno USA"] = df["Opening Weekend USA"] / 1e6
df["EE. UU."] = df["Gross USA"] / 1e6
df["Resto del mundo"] = df["Taquilla"] - df["EE. UU."]
df["Retorno"] = df["Taquilla"] / df["Presupuesto"]


# ---------- Paletas ----------
ROJO, AZUL, BLANCO, NEGRO = "#F0141E", "#0081C4", "#FFFFFF", "#000000"
GRIS = "#8A8A8A"

MONO_MARVEL = ["#FAB7BA", "#F66F75", "#F0141E", "#A80B12", "#69070B"]
MONO_DC     = ["#B2E5FF", "#66CBFF", "#0081C4", "#005C8C", "#003A59"]
ANALOGO     = ["#F0148C", "#F01455", "#F0141E", "#F04114", "#F07814"]
COMPLEMENTARIO = [ROJO, "#14F0E6"]
TRIADICO       = [ROJO, "#1EF014", "#141EF0"]
DIVERGENTE     = [AZUL, BLANCO, ROJO]
COLOR_COMPANIA = {"Marvel": ROJO, "DC": AZUL}



# ---------- Gráficas ----------
def grafica_1():
    fig = px.bar(df, x="Taquilla", y="Original Title", color="Company", orientation="h",
                 color_discrete_map=COLOR_COMPANIA,
                 hover_data={"Release": True, "Taquilla": ":,.0f", "Original Title": False},
                 labels={"Taquilla": "Taquilla mundial (millones USD)", "Original Title": "",
                         "Company": "Compañía", "Release": "Año"},
                 title="Taquilla mundial por película")
    fig.update_yaxes(categoryorder="total ascending")
    top = df.loc[df["Taquilla"].idxmax()]
    fig.add_annotation(x=top["Taquilla"], y=top["Original Title"],
                       text=f"Máximo: {top['Taquilla']:,.0f} M", ax=-90, ay=45)
    fig.update_layout(height=950)
    return fig


def grafica_2():
    fig = px.scatter(df, x="Presupuesto", y="Taquilla", color="Company",
                     color_discrete_map=COLOR_COMPANIA, marginal_x="rug", marginal_y="rug",
                     hover_name="Original Title",
                     hover_data={"Presupuesto": ":,.0f", "Taquilla": ":,.0f", "Retorno": ":.1f"},
                     labels={"Presupuesto": "Presupuesto (millones USD)",
                             "Taquilla": "Taquilla mundial (millones USD)", "Company": "Compañía"},
                     title="Presupuesto vs. taquilla mundial")
    tope = df["Presupuesto"].max()
    fig.add_trace(go.Scatter(x=[0, tope], y=[0, tope], mode="lines", name="Taquilla = presupuesto",
                             line=dict(color=GRIS, dash="dash"), hoverinfo="skip"), row=1, col=1)
    for titulo in ["Joker", "Avengers: Endgame", "Jonah Hex"]:
        p = df[df["Original Title"] == titulo].iloc[0]
        fig.add_annotation(x=p["Presupuesto"], y=p["Taquilla"], text=titulo, row=1, col=1)
    fig.update_layout(height=600)
    return fig


def grafica_3():
    anual = (df.groupby(["Release", "Company"])["Taquilla"].agg(["sum", "count"])
               .unstack().reindex(range(2004, 2020)).stack(future_stack=True)
               .fillna(0).reset_index())
    fig = px.line(anual, x="Release", y="sum", color="Company", markers=True,
                  color_discrete_map=COLOR_COMPANIA,
                  hover_data={"sum": ":,.0f", "count": ":.0f"},
                  labels={"Release": "Año", "sum": "Taquilla total (millones USD)",
                          "count": "Películas", "Company": "Compañía"},
                  title="Recaudación anual por compañía")
    pico = anual.loc[anual["sum"].idxmax()]
    fig.add_annotation(x=pico["Release"], y=pico["sum"],
                       text=f"Pico de {pico['Company']}: {pico['sum']:,.0f} M", ax=-100, ay=0)
    return fig


def grafica_4():
    fig = px.histogram(df, x="Rate", color="Company", marginal="rug", barmode="overlay",
                       opacity=0.65, color_discrete_map=COLOR_COMPANIA,
                       hover_data=["Original Title"],
                       labels={"Rate": "Calificación", "Company": "Compañía"},
                       title="Distribución de calificaciones")
    fig.update_traces(xbins=dict(start=3, end=9.5, size=0.5), selector=dict(type="histogram"))
    for comp, pos in [("Marvel", "top right"), ("DC", "top left")]:
        media = df.loc[df["Company"] == comp, "Rate"].mean()
        fig.add_vline(x=media, line_dash="dash", line_color=COLOR_COMPANIA[comp], row=1, col=1,
                      annotation_text=f"Media {comp}: {media:.2f}", annotation_position=pos)
    fig.update_layout(yaxis_title="Películas")
    return fig


def grafica_5():
    fig = px.box(df, x="Company", y="Taquilla", color="Company", points="all",
                 color_discrete_map=COLOR_COMPANIA, hover_name="Original Title",
                 hover_data={"Taquilla": ":,.0f", "Company": False},
                 labels={"Taquilla": "Taquilla mundial (millones USD)", "Company": "Compañía"},
                 title="Distribución de la taquilla por compañía")
    for comp, mediana in df.groupby("Company")["Taquilla"].median().items():
        fig.add_annotation(x=comp, y=mediana, text=f"Mediana: {mediana:,.0f} M",
                           xshift=110, showarrow=False)
    fig.update_layout(showlegend=False)
    return fig


def grafica_6():
    fig = px.scatter(df, x="Metascore", y="Rate", size="Taquilla", color="Company", size_max=40,
                     color_discrete_map=COLOR_COMPANIA, hover_name="Original Title",
                     hover_data={"Taquilla": ":,.0f"},
                     labels={"Rate": "Calificación del público", "Metascore": "Metascore (crítica)",
                             "Company": "Compañía", "Taquilla": "Taquilla (M USD)"},
                     title="Público vs. crítica (tamaño = taquilla)")
    fig.add_vline(x=df["Metascore"].median(), line_dash="dot", line_color=GRIS)
    fig.add_hline(y=df["Rate"].median(), line_dash="dot", line_color=GRIS)
    for titulo in ["Joker", "Black Panther", "The Dark Knight", "Catwoman"]:
        p = df[df["Original Title"] == titulo].iloc[0]
        fig.add_annotation(x=p["Metascore"], y=p["Rate"], text=titulo)
    fig.update_layout(height=600)
    return fig


def grafica_7():
    top = df.nlargest(10, "Retorno").sort_values("Retorno")
    fig = go.Figure()
    for _, p in top.iterrows():
        fig.add_shape(type="line", x0=0, x1=p["Retorno"], y0=p["Original Title"],
                      y1=p["Original Title"], line=dict(color=COLOR_COMPANIA[p["Company"]], width=2))
    for comp, color in COLOR_COMPANIA.items():
        s = top[top["Company"] == comp]
        fig.add_trace(go.Scatter(
            x=s["Retorno"], y=s["Original Title"], mode="markers+text", name=comp,
            marker=dict(color=color, size=14), text=[f"  {v:.1f}x" for v in s["Retorno"]],
            textposition="middle right", customdata=s[["Presupuesto", "Taquilla"]],
            hovertemplate="<b>%{y}</b><br>Presupuesto: %{customdata[0]:,.0f} M"
                          "<br>Taquilla: %{customdata[1]:,.0f} M<br>Retorno: %{x:.1f}x<extra></extra>"))
    fig.update_yaxes(categoryorder="array", categoryarray=top["Original Title"].tolist())
    fig.update_xaxes(range=[0, top["Retorno"].max() * 1.15], title="Veces el presupuesto")
    fig.update_layout(title="Top 10 por retorno sobre presupuesto", height=500)
    return fig


def grafica_8():
    cols = {"Rate": "Calificación", "Metascore": "Metascore", "Minutes": "Duración",
            "Release": "Año", "Presupuesto": "Presupuesto", "Estreno USA": "Estreno USA",
            "EE. UU.": "Taquilla USA", "Taquilla": "Taquilla mundial"}
    corr = df[list(cols)].rename(columns=cols).corr()
    fig = px.imshow(corr, text_auto=".2f", color_continuous_scale=DIVERGENTE, zmin=-1, zmax=1,
                    labels=dict(color="r"), title="Mapa de correlaciones")
    fig.update_layout(height=650)
    return fig


def grafica_9():
    prom = df.groupby("Company")[["EE. UU.", "Resto del mundo"]].mean()
    pct = prom.div(prom.sum(axis=1), axis=0)
    tonos = {"EE. UU.": [MONO_DC[3], MONO_MARVEL[3]],
             "Resto del mundo": [MONO_DC[1], MONO_MARVEL[1]]}   # orden: DC, Marvel
    fig = go.Figure()
    for zona, colores in tonos.items():
        fig.add_trace(go.Bar(
            x=prom.index, y=prom[zona], name=zona, marker_color=colores,
            text=[f"{zona}<br>{v:.0%}" for v in pct[zona]], textposition="inside",
            hovertemplate=f"%{{x}} · {zona}<br>%{{y:,.0f}} M en promedio<extra></extra>"))
    for comp, total in prom.sum(axis=1).items():
        fig.add_annotation(x=comp, y=total, text=f"Total: {total:,.0f} M", yshift=12, showarrow=False)
    fig.update_layout(barmode="stack", showlegend=False, height=550,
                      title="Recaudación promedio por película: EE. UU. y resto del mundo",
                      yaxis_title="Millones USD")
    return fig


def grafica_10():
    datos = df.copy()
    datos["Nivel"] = pd.cut(datos["Rate"], [0, 6.5, 7.5, 10.1], right=False,
                            labels=["Baja (<6.5)", "Media (6.5–7.4)", "Alta (7.5+)"]).astype(str)
    colores = {"Baja (<6.5)": TRIADICO[0], "Media (6.5–7.4)": TRIADICO[1],
               "Alta (7.5+)": TRIADICO[2], "(?)": "#D9D9D9"}
    fig = px.treemap(datos, path=[px.Constant("Total"), "Company", "Original Title"],
                     values="Taquilla", color="Nivel", color_discrete_map=colores,
                     title="Taquilla total por compañía y película (color = calificación)")
    fig.update_traces(hovertemplate="<b>%{label}</b><br>%{value:,.0f} M<br>"
                                    "%{percentRoot:.1%} del total<extra></extra>")
    for i, (nivel, color) in enumerate(list(colores.items())[:3]):
        fig.add_annotation(x=i * 0.25, y=-0.07, xref="paper", yref="paper", xanchor="left",
                           showarrow=False, text=f"<span style='color:{color}'>■</span> {nivel}")
    fig.update_layout(height=650, margin=dict(b=60))
    return fig


# ---------- Descripciones ----------
GRAFICAS = {
    1: ('Taquilla mundial por película', grafica_1,
        """**Qué muestra:** la recaudación mundial de las 39 películas.
- *Avengers: Endgame* lidera con 2,798 M, seguida de *Infinity War* con 2,048 M.
- Las cinco primeras son de Marvel.
- *Jonah Hex* es la más baja, con 11 M.

**Conclusión:** los éxitos más grandes del dataset son de Marvel."""),
    2: ('Presupuesto vs. taquilla', grafica_2,
        """**Qué muestra:** la relación entre inversión y recaudación; la línea marca donde la taquilla iguala al presupuesto.
- Correlación de 0.66: a mayor presupuesto, en general mayor taquilla.
- Solo *Catwoman* y *Jonah Hex* quedan debajo de la línea.
- *Joker* recauda mucho con poco presupuesto.

**Conclusión:** invertir más ayuda, pero no garantiza el resultado."""),
    3: ('Recaudación por año', grafica_3,
        """**Qué muestra:** la suma de taquilla por año; un cero significa que el dataset no tiene estrenos de esa compañía ese año.
- Marvel alcanza su máximo en 2019, con 5,058 M.
- El mejor año de DC es 2016, con 1,620 M.

**Conclusión:** Marvel crece de forma clara hacia 2019; DC es más irregular. Son pocas películas por año, así que es una lectura descriptiva."""),
    4: ('Distribución de calificaciones', grafica_4,
        """**Qué muestra:** cómo se reparten las calificaciones de cada compañía.
- Marvel promedia 7.48 y va de 6.7 a 8.5.
- DC promedia 6.81 y va de 3.3 a 9.0.

**Conclusión:** Marvel es más consistente; DC tiene tanto las mejores como las peores calificadas."""),
    5: ('Consistencia de la taquilla', grafica_5,
        """**Qué muestra:** mediana, dispersión y casos extremos de la taquilla.
- Mediana de Marvel: 854 M; de DC: 663 M.
- Marvel tiene los valores más altos y su mínimo (263 M) está muy por encima del de DC (11 M).

**Conclusión:** Marvel recauda más y tiene un piso más alto."""),
    6: ('Público vs. crítica', grafica_6,
        """**Qué muestra:** la opinión del público frente a la de la crítica; las líneas punteadas son las medianas.
- Correlación de 0.79: suelen coincidir.
- *Joker* gusta bastante más al público (8.7) que a la crítica (59).
- *Black Panther* es el caso contrario (7.3 y 88).

**Conclusión:** hay acuerdo general, con excepciones notables."""),
    7: ('Top 10 por retorno', grafica_7,
        """**Qué muestra:** las 10 películas que más veces recaudaron su presupuesto.
- *Joker* llega a 19.3 veces; la segunda, *Endgame*, a 7.9.
- 8 de las 10 son de Marvel.

**Conclusión:** Marvel rinde de forma constante, pero el caso más rentable es de DC."""),
    8: ('Correlación entre variables', grafica_8,
        """**Qué muestra:** la correlación lineal entre las variables numéricas.
- La taquilla mundial se asocia mucho con la de EE. UU. (0.94) y el estreno (0.93), aunque ambas son parte del total.
- Con presupuesto es 0.66 y con calificación 0.57.
- Todas las correlaciones son positivas.

**Conclusión:** un buen fin de semana de estreno anticipa una taquilla alta. Correlación no implica causalidad."""),
    9: ('Origen de la recaudación', grafica_9,
        """**Qué muestra:** de dónde viene la taquilla promedio (tono oscuro: EE. UU.; claro: resto del mundo).
- Marvel promedia 982 M por película y DC 606 M.
- EE. UU. aporta 38% en Marvel y 42% en DC.

**Conclusión:** en ambas la mayor parte viene de fuera de EE. UU."""),
    10: ('Reparto de la taquilla total', grafica_10,
        """**Qué muestra:** el peso de cada compañía y película en la recaudación total.
- Marvel concentra el 70% de la taquilla.
- Las películas con calificación alta (16 de 39) suman el 52%.

**Conclusión:** Marvel domina el volumen y las mejor calificadas pesan más."""),
}


# ---------- App ----------
app = Dash(__name__)
app.title = "Marvel vs. DC"

app.layout = html.Div(
    style={"maxWidth": "1000px", "margin": "0 auto", "fontFamily": "Arial, sans-serif"},
    children=[
        html.H1("Marvel vs. DC: calificaciones y taquilla (2004–2019)",
                style={"borderBottom": f"6px solid {ROJO}", "paddingBottom": "8px"}),
        dcc.Markdown("**Integrante:** Galileo Jiménez Millán"),
        dcc.Dropdown(
            id="selector",
            options=[{"label": f"{n}. {titulo}", "value": n}
                     for n, (titulo, _, _) in GRAFICAS.items()],
            value=1,
            clearable=False,
        ),
        html.H2(id="titulo", style={"color": AZUL}),
        dcc.Graph(id="grafica"),
        dcc.Markdown(id="descripcion"),
    ],
)


@app.callback(
    Output("titulo", "children"),
    Output("grafica", "figure"),
    Output("descripcion", "children"),
    Input("selector", "value"),
)
def actualizar(n):
    titulo, funcion, texto = GRAFICAS[n]
    return titulo, funcion(), texto


if __name__ == "__main__":
    app.run(debug=True)
