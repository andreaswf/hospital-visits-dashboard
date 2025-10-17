import pandas as pd
from dash import Input, Output, State, callback, ctx, html
from data import df, regions
from charts import create_map, create_bar_chart, create_graph
from logic import (
    reset_states, filter_treatment, filter_examination, handle_outliers,
    filter_month, handle_groupby_month, handle_groupby_years,
    clicked_region, clicked_hospital, info_box_text
)

def register_callbacks(app):
    """Register all Dash callbacks on the given app."""
    
    @callback(
        Output('map', 'figure'),
        Output('bar_chart', 'figure'),
        Output('info_box', 'children'),
        Output('region', 'data'),
        Output('hospital', 'data'),
        Input('treatment-dropdown', 'value'),
        Input('wait-time-radio-items', 'value'),
        Input('map', 'clickData'),
        Input('bar_chart', 'clickData'),
        Input('reset_button', 'n_clicks'),
        Input('chosen_date', 'data'),
        State('region', 'data'),
        State('hospital', 'data'),
        prevent_initial_call=False
    )
    def update_view(treatment_type, examination_type, clickData_map, clickData_bar, _n_clicks, chosen_date, region, hospital):
        """Update map, bar chart, info box, and selected region/hospital.

        Returns:
            tuple: (map_fig, bar_fig, info_children, region, hospital)
        """

        if ctx.triggered_id == 'reset_button':
            region, hospital, clickData_map, clickData_bar = reset_states()

        dff = df.copy()
        dff = filter_treatment(dff, treatment_type)
        dff = filter_examination(dff, examination_type)
        dff = handle_outliers(dff, examination_type)
        dff_month = filter_month(dff, chosen_date)

        info_box_needed = True
        if region is None:
            dff_view, region = clicked_region(dff_month, region, clickData_map, clickData_bar, ctx.triggered_id)
        elif region in regions:
            dff_view = dff_month[dff_month['Regionskode'] == region]
            if dff_view.empty:
                dff_view = dff_month
                info = html.Div([html.Div("Ingen data tilgænglig", className="header-bold"),
                                 html.Div("Ændre filtre eller klik på reset")])
                info_box_needed = False
                region, hospital, clickData_map, clickData_bar = reset_states()
            else:
                hospital = clicked_hospital(dff_month, hospital, clickData_map, clickData_bar, ctx.triggered_id)
        else:
            dff_view = dff_month

        dff_view, missing = handle_groupby_month(dff_view, region, examination_type)

        choro = create_map(dff_view, examination_type, missing, region, hospital)
        bar = create_bar_chart(dff_view, examination_type, region)

        info = info_box_text(dff_view, region, hospital, df) if info_box_needed else info
        return choro, bar, info, region, hospital


    @callback(
        Output('graph', 'figure'),
        Input('treatment-dropdown', 'value'),
        Input('wait-time-radio-items', 'value'),
        Input('map', 'clickData'),
        Input('bar_chart', 'clickData'),
        Input('reset_button', 'n_clicks'),
        Input('chosen_date', 'data'),
        State('region', 'data'),
        State('hospital', 'data'),
        prevent_initial_call=False
    )
    def update_graph(treatment_type, examination_type, clickData_map, clickData_bar, _n_clicks, chosen_date, region, hospital):

        chosen_ts = pd.to_datetime(chosen_date)

        if ctx.triggered_id == 'reset_button':
            region, hospital, clickData_map, clickData_bar = reset_states()

        dff = df.copy()
        dff = filter_treatment(dff, treatment_type)
        dff = filter_examination(dff, examination_type)
        dff = handle_outliers(dff, examination_type)

        if region is None:
            dff, region = clicked_region(dff, region, clickData_map, clickData_bar, ctx.triggered_id)
        elif region in regions:
            dff = dff[dff['Regionskode'] == region]
            hospital = clicked_hospital(dff, hospital, clickData_map, clickData_bar, ctx.triggered_id)

        dff_years = handle_groupby_years(dff, region, examination_type)
        graph = create_graph(dff_years, examination_type, region, chosen_ts)
        return graph


    @callback(
        Output('chosen_date', 'data'),
        Input('graph', 'clickData'),
        State('chosen_date', 'data'),
        prevent_initial_call=False
    )
    def update_chosen_date(clickData, current_date):
        if clickData and 'points' in clickData:
            return clickData['points'][0]['x']
        return current_date
