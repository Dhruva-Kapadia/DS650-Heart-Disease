import base64
import io

import pandas as pd
from dash import Dash, dcc, html, Input, Output, State, no_update

app = Dash(__name__)
server = app.server  # needed by hosts such as Render (gunicorn app:server)

# Columns the uploaded file must contain. Edit as the charts take shape.
REQUIRED_COLUMNS = [
    "age", "sex", "bmi", "cholesterol", "resting_bp",
    "hypertension", "diabetes", "family_history",
    "smoking_status", "physical_activity", "alcohol_intake",
    "heart_disease",
]


def chart_card(chart_id, title, graph_id=None):
    """One titled container per chart. Put the figure inside the 'body' div."""
    return html.Div(
        id=chart_id, className="chart-card",
        children=[
            html.H3(title, id=f"{chart_id}-title", className="chart-title"),
            html.Div(
                id=f"{chart_id}-body", className="chart-body",
                children=[dcc.Graph(id=graph_id)] if graph_id else [],
            ),
        ],
    )


app.layout = html.Div(
    id="main-container", className="container",
    children=[
        # ---- Header -------------------------------------------------------
        html.Div(id="header", children=[
            html.H1("Heart Disease Risk Dashboard"),
            html.P("Upload a patient CSV to build the four linked charts.",
                   id="subtitle"),
        ]),

        # ---- Upload -------------------------------------------------------
        html.Div(id="upload-section", children=[
            dcc.Upload(
                id="upload-data",
                children=html.Div(["Drag and drop a CSV file, or ",
                                   html.A("select a file")]),
                accept=".csv",
                multiple=False,
                style={
                    "width": "100%", "height": "70px", "lineHeight": "70px",
                    "borderWidth": "1px", "borderStyle": "dashed",
                    "borderRadius": "6px", "textAlign": "center",
                },
            ),
            html.P(id="upload-status"),
        ]),

        # Parsed data lives here so every chart callback can read it.
        # Fine for a template; for a 100k-row file consider server-side caching.
        dcc.Store(id="data-store"),

        # ---- Global controls (placeholder) --------------------------------
        html.Div(id="controls", children=[]),

        # ---- Charts -------------------------------------------------------
        html.Div(id="charts-grid", className="charts-grid", children=[
            chart_card("chart1", "Chart 1: BMI vs. cholesterol", "chart1-graph"),
            chart_card("chart2", "Chart 2: Age distribution", "chart2-graph"),
            chart_card("chart3", "Chart 3: Correlation heatmap", "chart3-graph"),
            # Chart 4 is the custom D3/React component, so no dcc.Graph here.
            chart_card("chart4", "Chart 4: Risk factor gaps (custom)"),
        ]),
    ],
)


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

    return (df.to_json(orient="split"),
            f"Loaded {filename}: {len(df):,} rows, {len(df.columns)} columns.")


if __name__ == "__main__":
    app.run(debug=True)