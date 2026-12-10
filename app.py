from dash import Dash, dcc, html, Input, Output, State, callback

app = Dash(__name__)

app.layout = html.Div(id="main-container", className="container",
                    children=[
                        html.Div(id='child1', className="simple_callback_parent", children=[
                            html.H2("Change the value in the text box to see callbacks in action"),
                            dcc.Input(id='input_comp', value='', type='text'),
                            dcc.Input(id='input_comp2', value='', type='text')
                            ]), 
                        html.Div(id='child2', children=[html.P(id='output_comp'), 
                                                        html.P(id='output_comp2')]),
                        html.Div([
                            html.H2("Enter text and click on the button to see how Dash State works"),
                            dcc.Input(id='input_comp3', value='', type='text'),
                            html.Button('Submit', id='button', style={'margin': 10}),
                            html.P(id="output_comp3")
                            ])
                    ]
                    )

@app.callback(
    Output('output_comp', 'children'),
    Output('output_comp2', 'children'),
    Output('output_comp3', 'children'),
    Input('input_comp', 'value'),
    Input('input_comp2', 'value'),
    Input('button', 'n_clicks'),
    State('input_comp3', 'value'),
    prevent_initial_call=True,
)
def myfunc1(in_value, in_value2, n_clicks, in_value3):
    return (
        f"You entered: {in_value}",
        f"Second value: {in_value2}",
        f"You have clicked: {n_clicks} number of times and entered: {in_value3}",
    )

if __name__ == '__main__':
    app.run(debug=True)