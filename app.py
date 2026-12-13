import base64
import io
from functools import lru_cache

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import plotly.io as pio
from dash import Dash, Input, Output, State, dcc, html, no_update

from age_chart import age_panel, register_age
from risk_chart import register_risk, risk_panel

app = Dash(__name__)
server = app.server  # needed by hosts such as Render (gunicorn app:server)

NO_COLOR, HD_COLOR = "#2a78d6", "#d9541e"  # no heart disease / heart disease

# Measures shown in the correlation heatmap (Chart 3), in display order.
HEATMAP_LABELS = {
    "age": "Age",
    "resting_bp": "Resting BP",
    "hypertension": "Hypertension",
    "st_depression": "ST depression",
    "cholesterol": "Cholesterol",
    "diabetes": "Diabetes",
    "bmi": "BMI",
    "hrv_score": "HRV score",
    "max_heart_rate": "Max heart rate",
}
LABEL_TO_COL = {v: k for k, v in HEATMAP_LABELS.items()}
UNITS = {
    "bmi": "BMI (kg/m²)",
    "cholesterol": "Total cholesterol (mg/dL)",
    "age": "Age (years)",
    "resting_bp": "Resting BP (mmHg)",
    "st_depression": "ST depression (mm)",
}

CHART_HEIGHT = 460  # px; every chart gets a fixed height so none collapse

# Chart 4 shows this pair until the user clicks a heatmap cell.
DEFAULT_PAIR = ("age", "st_depression")

# Columns the uploaded file must contain. Edit as the charts take shape.
REQUIRED_COLUMNS = list(HEATMAP_LABELS) + [
    "sex",
    "family_history",
    "smoking_status",
    "physical_activity",
    "alcohol_intake",
    "heart_disease",
]


def empty_figure(message="Upload a CSV to see this chart"):
    fig = go.Figure()
    fig.update_layout(
        xaxis_visible=False,
        yaxis_visible=False,
        annotations=[
            dict(
                text=message,
                showarrow=False,
                font=dict(size=14, color="#777"),
            )
        ],
        margin=dict(l=10, r=10, t=10, b=10),
        plot_bgcolor="rgba(0,0,0,0)",
        height=CHART_HEIGHT,
    )
    return fig


def kpi_tiles(df):
    """Summary tiles above the charts. Before upload they show dashes."""
    if df is None:
        items = [
            ("Patients", "–", "Upload a CSV to begin"),
            ("With heart disease", "–", ""),
            ("Median age, heart disease", "–", ""),
            ("Median age, no heart disease", "–", ""),
        ]
    else:
        hd = df["heart_disease"] == 1
        items = [
            ("Patients", f"{len(df):,}", f"{df.shape[1]} attributes"),
            ("With heart disease", f"{hd.mean():.1%}", f"{hd.sum():,} patients"),
            ("Median age, heart disease", f"{df.loc[hd, 'age'].median():.0f}", "years"),
            (
                "Median age, no heart disease",
                f"{df.loc[~hd, 'age'].median():.0f}",
                "years",
            ),
        ]
    return [
        html.Div(
            className="kpi",
            children=[
                html.Span(label, className="kpi-label"),
                html.Span(value, className="kpi-value"),
                html.Span(note, className="kpi-note"),
            ],
        )
        for label, value, note in items
    ]


# One shared Plotly look so every chart matches the page.
pio.templates["dashboard"] = go.layout.Template(
    layout=dict(
        font=dict(
            family="Segoe UI, -apple-system, Roboto, Helvetica, Arial, sans-serif",
            size=12,
            color="#344054",
        ),
        title=dict(font=dict(size=16, color="#101828"), x=0, xanchor="left"),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="white",
        xaxis=dict(
            automargin=True,
            gridcolor="#eef0f3",
            zerolinecolor="#d0d5dd",
            linecolor="#d0d5dd",
            ticks="",
            title_standoff=10,
        ),
        yaxis=dict(
            automargin=True,
            gridcolor="#eef0f3",
            zerolinecolor="#d0d5dd",
            linecolor="#d0d5dd",
            ticks="",
            title_standoff=10,
        ),
        colorway=["#2a78d6", "#d9541e"],
        hoverlabel=dict(bgcolor="white", bordercolor="#d0d5dd", font_size=12),
        legend=dict(font=dict(size=12)),
    )
)
pio.templates.default = "dashboard"


def chart_card(
    chart_id,
    eyebrow,
    graph_id=None,
    hint=None,
    wide=False,
    placeholder="Upload a CSV to see this chart",
):
    """A card with a small label, an optional hint chip, and the chart body.
    The figure's own title carries the takeaway, generated from the data."""
    header = [html.Span(eyebrow, className="chart-eyebrow")]
    if hint:
        header.append(html.Span(hint, className="chart-hint"))

    if graph_id:
        body_children = [
            dcc.Graph(
                id=graph_id,
                responsive=True,
                figure=empty_figure(placeholder),
                config={
                    "displaylogo": False,
                    "modeBarButtonsToRemove": ["lasso2d", "select2d"],
                },
                style={"height": f"{CHART_HEIGHT}px"},
            )
        ]
    elif chart_id == "chart1":
        body_children = age_panel()
    elif chart_id == "chart2":
        body_children = risk_panel()
    else:
        body_children = []

    return html.Div(
        id=chart_id,
        className="chart-card" + (" chart-card--wide" if wide else ""),
        children=[
            html.Div(header, id=f"{chart_id}-title", className="chart-header"),
            html.Div(
                id=f"{chart_id}-body",
                className="chart-body",
                children=body_children,
            ),
        ],
    )


app.layout = html.Div(
    id="page",
    children=[
        # ---- Top bar: title on the left, upload on the right -----------------
        html.Header(
            id="topbar",
            children=html.Div(
                className="topbar-inner",
                children=[
                    html.Div(
                        id="header",
                        children=[
                            html.H1("Heart Disease Risk Dashboard"),
                            html.P(
                                "Which patients should a prevention clinic invite for screening first?",
                                id="subtitle",
                            ),
                        ],
                    ),
                    html.Div(
                        id="upload-section",
                        children=[
                            dcc.Upload(
                                id="upload-data",
                                children=html.Div(
                                    [
                                        html.Span("↑", className="upload-icon"),
                                        html.Span("Upload CSV"),
                                        html.Span(
                                            " or drop a file here", className="upload-sub"
                                        ),
                                    ]
                                ),
                                accept=".csv",
                                multiple=False,
                                className="upload-box",  # styled in assets/style.css
                            ),
                            html.P(id="upload-status"),
                        ],
                    ),
                ],
            ),
        ),
        html.Main(
            id="main-container",
            className="container",
            children=[
                # Parsed data lives here so every chart callback can read it.
                # Fine for a template; for a 100k-row file consider server-side caching.
                dcc.Store(id="data-store"),
                # ---- Summary tiles (filled after upload) ---------------------------
                html.Div(id="kpi-row", className="kpi-row", children=kpi_tiles(None)),
                # ---- Global controls (placeholder) --------------------------------
                html.Div(id="controls", children=[]),
                # ---- Charts in story order. The 2 x 2 grid keeps the linked pair
                # (Chart 3 heatmap -> Chart 4 scatter) side by side in the second row.
                html.Div(
                    id="charts-grid",
                    className="charts-grid",
                    children=[
                        # Chart 1 is the custom SVG/React component, so no dcc.Graph here.
                        chart_card("chart1", "Chart 1 · Age distribution"),
                        # Chart 2 is the custom SVG/React component, so no dcc.Graph here.
                        chart_card("chart2", "Chart 2 · Risk factor gaps (custom)"),
                        chart_card(
                            "chart3",
                            "Chart 3 · Correlations",
                            "chart3-graph",
                            hint="Click a cell to update Chart 4 →",
                        ),
                        chart_card(
                            "chart4",
                            "Chart 4 · Relationship",
                            "chart4-graph",
                            hint="Linked to Chart 3",
                        ),
                    ],
                ),
            ],
        ),
    ],
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
@lru_cache(maxsize=2)
def parse_store(data_json):
    """Rebuild the DataFrame from the store (cached so clicks stay fast)."""
    return pd.read_json(io.StringIO(data_json), orient="split")


def label_of(col):
    return HEATMAP_LABELS.get(col, col)


def axis_title(col):
    return UNITS.get(col, label_of(col))


def strength_word(r):
    a = abs(r)
    if a < 0.1:
        return "barely related"
    if a < 0.3:
        return "weakly related"
    if a < 0.5:
        return "moderately related"
    return "strongly related"


def pair_from_click(click_data):
    """Return (x_col, y_col) for the clicked heatmap cell, else the default."""
    try:
        point = click_data["points"][0]
        x_col, y_col = LABEL_TO_COL[point["x"]], LABEL_TO_COL[point["y"]]
    except (TypeError, KeyError, IndexError):
        return DEFAULT_PAIR
    return (x_col, y_col) if x_col != y_col else DEFAULT_PAIR


# ---------------------------------------------------------------------------
# Upload
# ---------------------------------------------------------------------------
@app.callback(
    Output("data-store", "data"),
    Output("upload-status", "children"),
    Input("upload-data", "contents"),
    State("upload-data", "filename"),
    prevent_initial_call=True,
)
def load_upload(contents, filename):
    """Parse the uploaded CSV, check its columns, and store it as JSON."""
    if contents is None:
        return no_update, no_update
    try:
        _, encoded = contents.split(",", 1)
        df = pd.read_csv(io.StringIO(base64.b64decode(encoded).decode("utf-8")))
    except Exception:
        return None, "Could not read that file. Please upload a valid CSV."

    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        return None, f"Missing required columns: {', '.join(missing)}"

    return (
        df.to_json(orient="split"),
        f"Loaded {filename}: {len(df):,} rows, {len(df.columns)} columns.",
    )


@app.callback(Output("kpi-row", "children"), Input("data-store", "data"))
def update_kpis(data_json):
    return kpi_tiles(parse_store(data_json) if data_json else None)


# ---------------------------------------------------------------------------
# Chart 3: correlation heatmap. Clicking a cell selects a pair for Chart 4.
# ---------------------------------------------------------------------------
@app.callback(
    Output("chart3-graph", "figure"),
    Input("data-store", "data"),
    Input("chart3-graph", "clickData"),
)
def update_heatmap(data_json, click_data):
    if not data_json:
        return empty_figure()
    df = parse_store(data_json)
    cols = list(HEATMAP_LABELS)
    labels = list(HEATMAP_LABELS.values())
    corr = df[cols].corr().to_numpy()

    # Lower triangle only: rows are labels[1:], columns are labels[:-1].
    n = len(cols)
    z = np.full((n - 1, n - 1), np.nan)
    for i in range(n - 1):
        for j in range(i + 1):
            z[i, j] = corr[i + 1, j]
    text = np.where(np.isnan(z), "", np.char.mod("%.2f", z))

    fig = go.Figure(
        go.Heatmap(
            z=z,
            x=labels[:-1],
            y=labels[1:],
            text=text,
            texttemplate="%{text}",
            zmin=-1,
            zmax=1,
            zmid=0,
            xgap=2,
            ygap=2,
            hoverongaps=False,
            colorscale=[
                [0, "#1c5cab"],
                [0.25, "#9ec5f4"],
                [0.5, "#f3f3f1"],
                [0.75, "#f2b08f"],
                [1, "#b5400f"],
            ],
            colorbar=dict(
                title=dict(text="Pearson r", side="top"),
                thickness=10,
                len=0.55,
                outlinewidth=0,
            ),
            hovertemplate="%{y} vs. %{x}<br>r = %{z:.2f}<extra></extra>",
        )
    )

    # Outline the selected cell, if the click was on a valid one.
    try:
        point = click_data["points"][0]
        xl, yl = point["x"], point["y"]
    except (TypeError, KeyError, IndexError):
        xl = yl = None
    if (
        xl in labels[:-1]
        and yl in labels[1:]
        and labels.index(xl) < labels.index(yl)
    ):
        fig.add_shape(
            type="rect",
            line=dict(color="#1f1f1f", width=2),
            x0=labels[:-1].index(xl) - 0.5,
            x1=labels[:-1].index(xl) + 0.5,
            y0=labels[1:].index(yl) - 0.5,
            y1=labels[1:].index(yl) + 0.5,
        )

    fig.update_layout(
        title=dict(text="Age runs through most of the risk measures"),
        margin=dict(l=10, r=10, t=50, b=10),
        yaxis=dict(autorange="reversed", showgrid=False),
        xaxis=dict(showgrid=False, tickangle=-35),
        height=CHART_HEIGHT,
    )
    return fig


# ---------------------------------------------------------------------------
# Chart 4: scatter of the pair chosen in Chart 3 (default age vs. ST depression).
# ---------------------------------------------------------------------------
@app.callback(
    Output("chart4-graph", "figure"),
    Input("data-store", "data"),
    Input("chart3-graph", "clickData"),
)
def update_scatter(data_json, click_data):
    if not data_json:
        return empty_figure()
    df = parse_store(data_json)
    x_col, y_col = pair_from_click(click_data)

    r = df[x_col].corr(df[y_col])
    sample = df.sample(min(1500, len(df)), random_state=7)
    rng = np.random.default_rng(7)

    def jitter(series):
        # Yes/no measures sit on two values, so spread the points slightly.
        if series.nunique() <= 2:
            return series + rng.uniform(-0.08, 0.08, len(series))
        return series

    fig = go.Figure()
    for status, name, color in (
        (0, "No heart disease", NO_COLOR),
        (1, "Heart disease", HD_COLOR),
    ):
        part = sample[sample["heart_disease"] == status]
        fig.add_trace(
            go.Scatter(
                x=jitter(part[x_col]),
                y=jitter(part[y_col]),
                mode="markers",
                name=name,
                marker=dict(color=color, size=5, opacity=0.35),
                hovertemplate=(
                    f"{label_of(x_col)}: %{{x}}<br>"
                    f"{label_of(y_col)}: %{{y}}<extra>{name}</extra>"
                ),
            )
        )
        # Trend line uses every row, not only the sample.
        full = df[df["heart_disease"] == status]
        slope, intercept = np.polyfit(full[x_col], full[y_col], 1)
        xs = np.array([full[x_col].min(), full[x_col].max()])
        fig.add_trace(
            go.Scatter(
                x=xs,
                y=slope * xs + intercept,
                mode="lines",
                name=f"{name} trend",
                line=dict(color=color, width=3),
                showlegend=False,
                hoverinfo="skip",
            )
        )

    fig.update_layout(
        title=dict(
            text=(
                f"{label_of(x_col)} and {label_of(y_col)} are "
                f"{strength_word(r)} (r = {r:.2f})"
            ),
        ),
        xaxis_title=axis_title(x_col),
        yaxis_title=axis_title(y_col),
        legend=dict(
            orientation="h", y=1.02, x=1, xanchor="right", yanchor="bottom"
        ),
        margin=dict(l=10, r=10, t=70, b=10),
        height=CHART_HEIGHT,
    )
    return fig


# Register Chart 1 (age distribution & stacked risk) and Chart 2 (risk factor gaps) callbacks
register_age(app, parse_store)
register_risk(app, parse_store)


if __name__ == "__main__":
    app.run(debug=True)