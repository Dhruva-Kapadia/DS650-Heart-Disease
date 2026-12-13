# Heart Disease Risk Dashboard
DS 650 - Introduction to Data Visualization | Fall 2026

## Project Description

For this project, we created an interactive dashboard using Dash to explore
how different health and lifestyle factors relate to heart disease. Our
visualizations focus on the relationship between BMI and cholesterol,
differences in age distributions, correlations between risk factors, and
the prevalence of risk factors among individuals with and without heart disease.

## Dataset

[Heart Disease Prediction Dataset 2026](https://www.kaggle.com/datasets/mohankrishnathalla/heart-disease-prediction-dataset-2026)

The dataset contains 100,000 synthetic records and 27 attributes.
The CSV file is included in this repository.

## How to Run Locally

1. Download or clone this repository and open the project folder.
2. Open a terminal and create a virtual environment.

```bash
python3 -m venv .venv
```

3. Activate the virtual environment.

Mac/Linux:
```bash
source .venv/bin/activate
```

Windows (Command Prompt):
```bash
.venv\Scripts\activate
```

4. Install the required packages.

```bash
python -m pip install -r requirements.txt
```

5. Run the application.

```bash
python app.py
```

6. Open http://127.0.0.1:8050/ in your browser and upload the
`heart_disease_prediction_2026.csv` file included in the repository.(change)

## Contributions

**Dana Pinadella:** Created the custom dumbbell chart comparing risk
factor percentages between individuals with and without heart disease.
Implemented the filtering, sorting, and hover interactions, integrated
Chart 2 into the dashboard, and wrote the README.

**Dhruva Kapadia:** Implemented page layout, correlation heatmap
and the grouped scatter plot linked with it (Chart 3 and 4). Implemented
correlation derivation, dash callbacks for hover, click, and tooltip
interactions, and integrated chart into the dashboard.

**David So:** Created Chart 1 consisting of a stacked bar chart and box-whisker plot
with dropdown filtering to visualize differences in the proportion of patients with or
without heart disease that have underlying risk factors as well as patient sex. The box
and whisker plot aims to show a statistically significant age gap between people with and
without heart disease.