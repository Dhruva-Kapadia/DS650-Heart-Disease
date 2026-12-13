"""Chart 2: Risk factor gaps (custom chart)"""

import pandas as pd
from dash import Input, Output, dcc, html
from dash.development.base_component import Component

__version__ = "1.0.0"


# Custom Dash component connected to risk.js
class RiskGaps(Component):
    _namespace = "risk_chart"
    _type = "RiskGaps"
    _children_props = []
    _base_nodes = ["children"]

    def __init__(self, id, rows):
        self._prop_names = self.available_properties = ["id", "rows"]
        self._valid_wildcard_attributes = self.available_wildcard_properties = []
        super().__init__(id=id, rows=rows)


# Risk factors included in the visualization
# For categorical attributes, the first category represents the risk factor.
FACTORS = [
    ("hypertension", "Hypertension", None),
    ("diabetes", "Diabetes", None),
    ("family_history", "Family history", None),
    ("smoking_status", "Current smoking",
     ["current", "former", "never"]),
    ("physical_activity", "Sedentary",
     ["sedentary", "light", "active", "very active"]),
    ("alcohol_intake", "Heavy drinking",
     ["heavy", "moderate", "non-drinker"]),
]


# Chart layout and dropdown controls
def risk_panel():
    return html.Div([
        html.H3(
            "Upload a CSV to compare risk factors",
            id="risk-title"
        ),

        html.Div([
            html.Label([
                "Recorded sex",
                dcc.Dropdown(
                    options=["All", "Female", "Male"],
                    value="All",
                    id="risk-sex",
                    clearable=False
                )
            ]),

            html.Label([
                "Order factors by",
                dcc.Dropdown(
                    options=["Largest gap", "With disease %", "Alphabetical"],
                    value="Largest gap",
                    id="risk-order",
                    clearable=False
                )
            ])
        ], className="risk-controls"),

        RiskGaps(id="risk-gaps", rows=[])

    ], className="risk-panel")


# Calculate risk factor percentages for both heart disease groups
def summarize(df, sex, order):

    # Filter the dataset based on the selected sex
    if sex != "All":
        df = df[df.sex.astype(str).str.strip().str.lower() == sex.lower()]

    disease = pd.to_numeric(df.heart_disease, errors="coerce")
    rows = []

    for col, label, categories in FACTORS:

        # Process categorical attributes
        if categories:
            values = df[col].astype(str).str.strip().str.lower()
            valid = values.isin(categories)
            positive = values.eq(categories[0])

        # Process binary attributes (0 = No, 1 = Yes)
        else:
            values = pd.to_numeric(df[col], errors="coerce")
            valid = values.isin([0, 1])
            positive = values.eq(1)

        row = dict(label=label)

        # Calculate the count and percentage for each group
        for group, key in enumerate(["no", "yes"]):
            mask = disease.eq(group) & valid
            total = int(mask.sum())

            if not total:
                break

            count = int((mask & positive).sum())

            row[key] = dict(
                count=count,
                total=total,
                pct=100 * count / total
            )

        # Calculate the percentage point difference between groups
        if "yes" in row:
            row["gap"] = row["yes"]["pct"] - row["no"]["pct"]
            rows.append(row)

    if not rows:
        return "Both disease groups need valid factor data", []

    # Identify the risk factor with the largest difference
    largest = max(rows, key=lambda r: abs(r["gap"]))
    gap = abs(largest["gap"])
    tied = sum(abs(r["gap"]) == gap for r in rows) > 1

    # Update the chart title based on the results
    verb = "ties for the largest gap" if tied else "has the largest gap"
    title = f'{largest["label"]} {verb} ({gap:.1f} pp)'

    if gap == 0:
        title = "Both groups have equal percentages for each displayed factor"

    # Sort the risk factors based on the selected dropdown option
    sort_key = {
        "Largest gap": lambda r: -abs(r["gap"]),
        "With disease %": lambda r: -r["yes"]["pct"],
        "Alphabetical": lambda r: r["label"]
    }

    return title, sorted(rows, key=sort_key[order])


# Update the visualization when the dataset or dropdown selections change
def register_risk(app, parse_store):

    @app.callback(
        Output("risk-title", "children"),
        Output("risk-gaps", "rows"),
        Input("data-store", "data"),
        Input("risk-sex", "value"),
        Input("risk-order", "value")
    )
    def update_risk(data, sex, order):
        if not data:
            return "Upload a CSV to compare risk factors", []

        return summarize(parse_store(data), sex, order)