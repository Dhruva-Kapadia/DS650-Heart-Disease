"""Chart 1: Age distribution (box plot or line plot, switched by a toggle) & risk factor stacked comparison."""

import numpy as np
import pandas as pd
from dash import Input, Output, dcc, html
from dash.development.base_component import Component

try:
    from scipy import stats as scipy_stats
except ImportError:  # Fallback if scipy is not installed
    scipy_stats = None

__version__ = "1.0.0"

FACTORS = [
    ("hypertension", "Hypertension", None),
    ("diabetes", "Diabetes", None),
    ("family_history", "Family history", None),
    ("smoking_status", "Current smoking", ["current", "former", "never"]),
    ("physical_activity", "Sedentary", ["sedentary", "light", "active", "very active"]),
    ("alcohol_intake", "Heavy drinking", ["heavy", "moderate", "non-drinker"]),
]

FACTOR_LABELS = {col: label for col, label, _ in FACTORS}
LABEL_TO_COL = {label: col for col, label, _ in FACTORS}


class AgeDistribution(Component):
    """Custom Dash component connected to assets/age.js."""

    _namespace = "age_chart"
    _type = "AgeDistribution"
    _children_props = []
    _base_nodes = ["children"]

    def __init__(self, id, payload=None):
        self._prop_names = self.available_properties = ["id", "payload"]
        self._valid_wildcard_attributes = self.available_wildcard_properties = []
        super().__init__(id=id, payload=payload or {})


def age_panel():
    return html.Div(
        [
            html.H3(
                "Upload a CSV to compare age and risk factors",
                id="age-title",
            ),
            html.Div(
                [
                    html.Label(
                        [
                            "Selected risk factor",
                            dcc.Dropdown(
                                options=[label for _, label, _ in FACTORS],
                                value="Hypertension",
                                id="age-factor",
                                clearable=False,
                            ),
                        ]
                    ),
                    html.Label(
                        [
                            "Recorded sex",
                            dcc.Dropdown(
                                options=["All", "Female", "Male"],
                                value="All",
                                id="age-sex",
                                clearable=False,
                            ),
                        ]
                    ),
                    html.Label(
                        [
                            "Age view",
                            dcc.RadioItems(
                                options=[
                                    {"label": "Box plot", "value": "box"},
                                    {"label": "Line plot", "value": "line"},
                                ],
                                value="box",
                                id="age-view",
                                inline=True,
                                className="age-view-toggle",
                            ),
                        ]
                    ),
                    html.Label(
                        [
                            "Age points",
                            dcc.Dropdown(
                                options=[
                                    {"label": "Outliers only (Tableau)", "value": "outliers"},
                                    {"label": "None", "value": "false"},
                                ],
                                value="outliers",
                                id="age-points",
                                clearable=False,
                            ),
                        ]
                    ),
                ],
                className="age-controls",
            ),
            AgeDistribution(id="age-viz", payload={}),
        ],
        className="age-panel",
    )


def _factor_series(df, factor_col):
    """Return numeric series where 1.0 = risk factor present, 0.0 = absent, NaN = invalid."""
    spec = next((item for item in FACTORS if item[0] == factor_col), None)
    if spec is None:
        return pd.Series(dtype="float64")

    col, _, categories = spec
    if categories:
        vals = df[col].astype(str).str.strip().str.lower()
        valid = vals.isin(categories)
        out = pd.Series(np.nan, index=df.index, dtype="float64")
        out.loc[valid] = vals.loc[valid].eq(categories[0]).astype(float)
        return out

    vals = pd.to_numeric(df[col], errors="coerce")
    valid = vals.isin([0, 1])
    out = pd.Series(np.nan, index=df.index, dtype="float64")
    out.loc[valid] = vals.loc[valid].eq(1.0).astype(float)
    return out


def _box_stats(values):
    """Compute Tukey box plot statistics (q1, median, q3, lower fence, upper fence, outliers)."""
    s = pd.to_numeric(pd.Series(values), errors="coerce").dropna()
    if s.empty:
        return None

    q1 = float(np.percentile(s, 25))
    med = float(np.percentile(s, 50))
    q3 = float(np.percentile(s, 75))
    iqr = q3 - q1

    lower_bound = q1 - 1.5 * iqr
    upper_bound = q3 + 1.5 * iqr

    in_fence = s[(s >= lower_bound) & (s <= upper_bound)]
    lower_fence = float(in_fence.min()) if not in_fence.empty else float(s.min())
    upper_fence = float(in_fence.max()) if not in_fence.empty else float(s.max())

    outliers = [float(v) for v in s[(s < lower_bound) | (s > upper_bound)].tolist()]

    return {
        "n": int(len(s)),
        "mean": float(s.mean()),
        "q1": q1,
        "median": med,
        "q3": q3,
        "lowerFence": lower_fence,
        "upperFence": upper_fence,
        "outliers": outliers,
    }


def _significance_summary(no_ages, yes_ages):
    """Check whether age differs significantly between heart disease groups."""
    a = pd.to_numeric(pd.Series(no_ages), errors="coerce").dropna().to_numpy()
    b = pd.to_numeric(pd.Series(yes_ages), errors="coerce").dropna().to_numpy()
    if len(a) < 2 or len(b) < 2:
        return "Age comparison across heart disease groups", None

    diff_med = float(np.median(b) - np.median(a))
    p_val = None
    if scipy_stats is not None:
        _, p_val = scipy_stats.ttest_ind(a, b, equal_var=False)
        p_val = float(p_val)

    if p_val is not None:
        if p_val < 0.05:
            p_str = "p < 0.001" if p_val < 0.001 else f"p = {p_val:.3f}"
            return f"Statistically significant difference in ages ({p_str})", p_val
        return f"No statistically significant difference in ages (p = {p_val:.3f})", p_val

    if abs(diff_med) >= 3:
        return "Statistically significant difference in ages", None
    return "Small difference in median ages", None


def _is_capped(counts, end, neighbor):
    """An end age counts as capped when it holds far more patients than the age
    next to it (29 and 80 in the course dataset hold everyone younger/older)."""
    return bool(counts.get(end, 0) > 1.5 * max(1, counts.get(neighbor, 0)))


def _age_counts(df, disease):
    """Patients per single year of age, split by heart disease status."""
    ages = pd.to_numeric(df["age"], errors="coerce").round()
    ok = ages.notna() & disease.isin([0, 1])
    if not ok.any():
        return None
    table = pd.crosstab(ages[ok].astype(int), disease[ok].astype(int))
    for col in (0, 1):
        if col not in table.columns:
            table[col] = 0
    table = table.sort_index()
    totals = table[0] + table[1]
    ages_list = table.index.tolist()

    # Ages 29 and 80 pool everyone younger/older, so their counts spike.
    # Leave any such capped end out of the line plot.
    keep = list(ages_list)
    if len(keep) > 2 and _is_capped(totals, keep[0], keep[1]):
        keep = keep[1:]
    if len(keep) > 2 and _is_capped(totals, keep[-1], keep[-2]):
        keep = keep[:-1]

    points = [
        {"age": int(a), "no": int(table.at[a, 0]), "yes": int(table.at[a, 1])}
        for a in keep
    ]

    # Takeaway: the age from which heart disease cases outnumber the rest.
    behind = [pt["age"] for pt in points if pt["yes"] <= pt["no"]]
    ahead = [pt["age"] for pt in points if pt["yes"] > pt["no"]]
    if not ahead:
        title = "Fewer patients with heart disease than without at every age"
    elif not behind:
        title = "More patients with heart disease than without at every age"
    else:
        title = f"Distribution of patients by age (heart disease cases vs. non-cases)"

    return {"points": points, "title": title}


def summarize_age(df, factor_label, sex, point_mode, view="box"):
    if point_mode not in ("outliers", "false"):
        point_mode = "outliers"
    if view not in ("box", "line"):
        view = "box"

    if sex != "All":
        df = df[df["sex"].astype(str).str.strip().str.lower() == sex.lower()]

    factor_col = LABEL_TO_COL.get(factor_label, "hypertension")
    chosen_label = FACTOR_LABELS.get(factor_col, factor_label)

    disease = pd.to_numeric(df["heart_disease"], errors="coerce")
    factor_present = _factor_series(df, factor_col)

    stacked_groups = []
    for status_val, group_label in [(0, "No"), (1, "Yes")]:
        mask = disease.eq(status_val) & factor_present.notna()
        total = int(mask.sum())
        if total > 0:
            yes_count = int((mask & factor_present.eq(1.0)).sum())
            no_count = total - yes_count
            yes_pct = 100.0 * yes_count / total
            no_pct = 100.0 * no_count / total
        else:
            yes_count = no_count = 0
            yes_pct = no_pct = 0.0

        stacked_groups.append(
            {
                "key": "yes" if status_val == 1 else "no",
                "label": group_label,
                "total": total,
                "yesCount": yes_count,
                "noCount": no_count,
                "yesPct": yes_pct,
                "noPct": no_pct,
            }
        )

    no_ages = df.loc[disease.eq(0), "age"]
    yes_ages = df.loc[disease.eq(1), "age"]

    box_groups = [
        {
            "key": "no",
            "label": "No Heart\nDisease",
            "shortLabel": "No Heart Disease",
            "color": "#2a78d6",
            "stats": _box_stats(no_ages),
        },
        {
            "key": "yes",
            "label": "Heart\nDisease",
            "shortLabel": "Heart Disease",
            "color": "#d9541e",
            "stats": _box_stats(yes_ages),
        },
    ]

    sig_title, p_val = _significance_summary(no_ages, yes_ages)
    line = _age_counts(df, disease)
    if view == "line" and line:
        headline = f"{line['title']} · {chosen_label}"
    else:
        headline = f"{sig_title} · {chosen_label}"

    payload = {
        "factorLabel": chosen_label,
        "sex": sex,
        "pointMode": point_mode,
        "stackedTitle": "Risk Factors: With or Without Heart Disease",
        "stackedSubtitle": chosen_label,
        "stackedYLabel": "% of Total Count of Heart Disease",
        "stacked": stacked_groups,
        "boxTitle": sig_title,
        "boxHeader": "Heart Disease",
        "boxYLabel": "Age",
        "pValue": p_val,
        "boxes": box_groups,
        "view": view,
        "lineTitle": line["title"] if line else "Patients by age",
        "lineHeader": "Patients at each age",
        "lineYLabel": "Number of patients",
        "lineXLabel": "Age (years)",
        "linePoints": line["points"] if line else [],
    }
    return headline, payload


def register_age(app, parse_store):
    @app.callback(
        Output("age-title", "children"),
        Output("age-viz", "payload"),
        Output("age-points", "disabled"),
        Input("data-store", "data"),
        Input("age-factor", "value"),
        Input("age-sex", "value"),
        Input("age-points", "value"),
        Input("age-view", "value"),
    )
    def update_age(data, factor_label, sex, point_mode, view):
        # "Age points" only applies to the box plot, so grey it out in line view.
        points_off = view == "line"
        if not data:
            return "Upload a CSV to compare age and risk factors", {}, points_off
        headline, payload = summarize_age(
            parse_store(data), factor_label, sex, point_mode, view
        )
        return headline, payload, points_off