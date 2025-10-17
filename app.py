from dash import Dash, html, dcc
from data import df, get_treatments
from callbacks import register_callbacks

app = Dash(__name__, suppress_callback_exceptions=True)

app.layout = html.Div([
    dcc.Store(id='region', data=None),
    dcc.Store(id='hospital', data=None),
    dcc.Store(id='chosen_date', data='2024-10'),
    html.Div([
        html.H1('Ventetider i det danske sundhedsvæsen', className='header'),
        html.Div([
            html.Div([
                dcc.Dropdown(
                    options=get_treatments(df),
                    placeholder='Søg efter behandling...',
                    id="treatment-dropdown",
                    className='dropdown'
                )
            ], className='dropdown-container'),
            html.Div([
                dcc.RadioItems(
                    options=[
                        {'label': 'Undersøgelse', 'value': 'Ventetid til undersøgelse'},
                        {'label': 'Ambulant behandling', 'value': 'Ventetid til ambulant behandling'},
                        {'label': 'Behandling med indlæggelse', 'value': 'Ventetid til behandling ved indlæggelse'}
                    ],
                    value='Ventetid til undersøgelse',
                    inline=True,
                    id='wait-time-radio-items',
                    className='radio-items'
                )
            ], className='radio-items-container'),
            html.Div([ html.Button('Nulstil', id='reset_button', n_clicks=0, className='button') ],
                     className='button-container'),
        ], className='controls-container'),
    ], className='sticky-wrapper'),

    html.Div([
        html.Div([ html.Div(id='info_box') ], className='info-container'),
        html.Div([ dcc.Graph(id='map', config={'scrollZoom': False, 'displayModeBar': True,
                                               'modeBarButtonsToRemove': ['select2d','lasso2d']}) ],
                 className='graph-container'),
        html.Div([ dcc.Graph(id='bar_chart', config={'displayModeBar': False}) ],
                 className='graph-container'),
    ], className='graph-section'),

    html.Div([ dcc.Graph(id='graph', config={'displayModeBar': False}) ],
             className='lower-graph'),
])

register_callbacks(app)

if __name__ == "__main__":
    app.run(debug=False)
