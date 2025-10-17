import pandas as pd
import plotly.graph_objects as go
from data import get_geojson, regions

def _scale(dataframe, wait_time_col):
    """Compute min and max scale limits for color mapping.

    Args:
        dataframe (pd.DataFrame): Source data.
        wait_time_col (str): Wait-time column name.

    Returns:
        tuple: (min_value, max_value) for color scale.
    """
    return max(0, dataframe[wait_time_col].min()-2.5), dataframe[wait_time_col].max()+2.5

def create_map(dataframe, wait_time_col, missing_regions_df, region, hospital):
    """Create a choropleth or scattergeo map of wait times.

    Args:
        dataframe (pd.DataFrame): Data to visualize.
        wait_time_col (str): Wait-time column name.
        missing_regions_df (pd.DataFrame): Regions without data.
        region (str | None): Selected region code or None.
        hospital (str | None): Selected hospital.

    Returns:
        plotly.graph_objects.Figure: Map figure object.
    """
    scale_min, scale_max = _scale(dataframe, wait_time_col)
    red = ['#fee5d9', '#fcae91', '#fb6a4a', '#de2d26', '#a50f15']
    geojson_data = get_geojson()

    if region is None:
        size = 10
        color_scale, show_scale = red, True
    elif region in regions:
        size = 20
        color_scale, show_scale = [[0,'rgb(255,255,209)'],[1,'rgb(255,255,209)']], False

    fig = go.Figure()
    choro_map = go.Choropleth(
        geojson=geojson_data,
        locations=dataframe['Regionskode'],
        featureidkey='properties.id',
        z=dataframe[wait_time_col],
        zmin=scale_min, zmax=scale_max,
        colorscale=color_scale, showscale=show_scale,
        colorbar=dict(title='Uger', len=0.8, lenmode='fraction', tickformat='0', thickness=20),
        hovertext=([
            f"{r}<br>Ventetid: {w} uger"
            for r, w in zip(dataframe['Institutionsejer'], dataframe[wait_time_col].round(0).astype(str))
        ] if not region else None),
        hoverinfo='text' if not region else 'none'
    )
    fig.add_trace(choro_map)

    if not missing_regions_df.empty:
        fig.add_trace(go.Choropleth(
            geojson=geojson_data,
            locations=missing_regions_df['Regionskode'],
            featureidkey='properties.id',
            z=missing_regions_df[wait_time_col],
            zmin=-1, zmax=0, colorscale=[[0,'grey'],[1,'white']], showscale=False,
            hovertext=([
                f"{r}<br>Behandlingen tilbydes ikke"
                for r in dataframe.get('Institutionsejer', dataframe['Regionskode'])
            ] if region is None else None),
            hoverinfo='text' if region is None else 'none',
            customdata=['disabled'] * len(missing_regions_df)
        ))

    if region in regions:
        red = ['#fee5d9', '#fcae91', '#fb6a4a', '#de2d26', '#a50f15']
        custom = dataframe['Sundhedsinstitution']
        fig.add_trace(go.Scattergeo(
            lat=dataframe['lat'], lon=dataframe['lon'], mode='markers',
            marker=dict(symbol='cross', size=size, line=dict(width=1.5, color="Black"),
                        colorscale=red, showscale=True,
                        colorbar=dict(title='Uger', len=0.8, lenmode='fraction', tickformat='0', thickness=20),
                        color=dataframe[wait_time_col],
                        cmin=dataframe[wait_time_col].min(), cmax=dataframe[wait_time_col].max()),
            hovertext=[
                f"{i}<br>Ventetid: {w} uger"
                for i, w in zip(dataframe['Sundhedsinstitution'], dataframe[wait_time_col].round(0).astype(str))
            ],
            hoverinfo='text', customdata=custom, showlegend=False
        ))
        if hospital is not None:
            hi = dataframe[dataframe['Sundhedsinstitution'] == hospital]
            fig.add_trace(go.Scattergeo(
                lat=hi['lat'], lon=hi['lon'], mode='markers',
                marker=dict(color="rgba(0,0,0,0)", symbol='cross', size=size,
                            line=dict(width=3, color="Black"), showscale=False),
                hovertext=[
                    f"{i}<br>Ventetid: {w} uger"
                    for i, w in zip(hi['Sundhedsinstitution'], hi[wait_time_col].round(0).astype(str))
                ],
                hoverinfo='text', customdata=hi['Sundhedsinstitution'], showlegend=False
            ))

    fig.update_geos(fitbounds="locations", visible=False)
    fig.update_layout(geo={'projection_type':'mercator'},
                      margin={'t':30,'l':10,'b':10,'r':10}, dragmode='zoom')
    return fig

def create_bar_chart(dataframe, wait_time_col, region):
    """Create a bar chart of wait times per region or hospital.

    Args:
        dataframe (pd.DataFrame): Data to visualize.
        wait_time_col (str): Wait-time column name.
        region (str | None): Selected region code or None.

    Returns:
        plotly.graph_objects.Figure: Bar chart figure object.
    """
    if region is None:
        key, custom, x_labels = 'Regionskode', None, dataframe['Institutionsejer']
    else:
        key, custom, x_labels = 'Sundhedsinstitution', dataframe['Regionskode'], dataframe['Sundhedsinstitution']

    fig = go.Figure()
    fig.add_trace(go.Bar(
        x=dataframe[key], y=dataframe[wait_time_col], text=dataframe[wait_time_col].round(2),
        customdata=custom, hovertemplate='<b>%{x}</b><br>Ventetid: %{y} uger<br><extra></extra>'
    ))
    fig.update_layout(
        margin={'t':30,'l':10,'b':10,'r':10},
        yaxis_title='Ventetid (uger)',
        yaxis=dict(range=[0, 2.5 + dataframe[wait_time_col].max()]),
        xaxis=dict(tickvals=dataframe[key], ticktext=x_labels),
    )
    return fig

def create_graph(dataframe, examination_col, region, chosen_date):
    """Create a line graph of wait times over time.

    Args:
        dataframe (pd.DataFrame): Aggregated time-series data.
        examination_col (str): Wait-time column name.
        region (str | None): Selected region code or None.
        chosen_date (str | pd.Timestamp): Highlighted date.

    Returns:
        plotly.graph_objects.Figure: Time-series figure object.
    """
    key = 'Institutionsejer' if region is None else 'Sundhedsinstitution'
    labels = {'Institutionsejer': 'Region', 'Sundhedsinstitution': 'Hopsital'}

    fig = go.Figure()
    for name in dataframe[key].unique():
        d = dataframe[dataframe[key] == name]
        fig.add_trace(go.Scatter(x=d['Indberetningsdato'], y=d[examination_col],
                                 mode='lines+markers', name=name))

    fig.add_vline(x=pd.to_datetime(chosen_date), line_width=2, line_color="black")
    fig.add_annotation(x=chosen_date, xref='x', yref='paper', y=1.1, text="Valgte dato",
                       showarrow=False, font=dict(size=20, color="black"), align="center")

    min_date = dataframe['Indberetningsdato'].min()
    max_date = '2024-11-01 00:00:00'
    fig.update_layout(
        margin={'t':40,'l':10,'b':10,'r':10},
        xaxis_title='Dato', yaxis_title='Ventetid (uger)',
        legend_title=labels[key], hovermode='x unified', hoverlabel=dict(namelength=-1),
        xaxis=dict(range=[min_date, max_date], title='Dato')
    )
    return fig
