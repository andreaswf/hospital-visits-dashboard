import pandas as pd
from dash import html
from data import regions

def reset_states():
    """Reset region, hospital, and click states to None.

    Returns:
        tuple: (region, hospital, clickData_map, clickData_bar) all None.
    """
    return None, None, None, None

def filter_treatment(df, treatment):
    """Filter rows by selected treatment (unless 'All treatments').

    Args:
        df (pd.DataFrame): Source dataset.
        treatment (str): Treatment name or 'All treatments'.

    Returns:
        pd.DataFrame: Filtered dataframe.
    """
    if treatment != 'All treatments':
        df = df[df['Behandlingsnavn'] == treatment]
    return df 

def filter_examination(df, col):
    """Drop rows with missing values in the given column.

    Args:
        df (pd.DataFrame): Source dataset.
        col (str): Column to require non-null.

    Returns:
        pd.DataFrame: Filtered dataframe.
    """
    return df.dropna(subset=[col])

def handle_outliers(df, col):
    """Cap values at the 95th percentile per reporting month.

    Args:
        df (pd.DataFrame): Source dataset.
        col (str): Column to cap.

    Returns:
        pd.DataFrame: Dataframe with capped values.
    """
    cap_values = df.groupby('Indberetningsdato')[col].transform(lambda x: x.quantile(0.95))
    df[col] = df[col].clip(upper=cap_values)
    return df

def filter_month(df, chosen_date):
    """Keep rows for the chosen reporting month.

    Args:
        df (pd.DataFrame): Source dataset.
        chosen_date (str | pd.Timestamp): Month to filter on.

    Returns:
        pd.DataFrame: Month-filtered dataframe.
    """
    latest = pd.to_datetime(chosen_date)
    return df[df['Indberetningsdato'] == latest]

def handle_groupby_month(df, region, examination_type):
    """Aggregate for current view (DK or region) and mark missing regions.

    Args:
        df (pd.DataFrame): Source dataset.
        region (str | None): Selected region code or None.
        examination_type (str): Wait-time column name.

    Returns:
        tuple: (aggregated_df, missing_regions_df)
    """
    missing_regions = pd.DataFrame(columns=['Institutionsejer', examination_type, 'Regionskode'])
    if region is None:
        df = (
            df.groupby(['Institutionsejer'], as_index=False)
            .agg({
                examination_type: 'mean',
                'Regionskode' : 'first'
            })
        )
        for region in regions:
            if region not in df['Regionskode'].values:
                dummy_row = pd.DataFrame({'Institutionsejer': 'test', examination_type: -1, 'Regionskode': region}, index=[0])
                missing_regions = pd.concat([missing_regions, dummy_row], ignore_index=True)
    elif region in regions:
        df = (
            df.groupby(['Institutionsejer', 'Sundhedsinstitution', 'lat', 'lon'], as_index=False)
            .agg({
                examination_type: 'mean',
                'Regionskode' : 'first',
                'B_By': 'first',
                'B_Postnummer': 'first',
                'Besoegsadresse': 'first',
                'tlf': 'first',
                'hjemmeside': 'first'
            })
        )
    df[examination_type] = df[examination_type].round(0).astype(int)
    
    return df, missing_regions

def handle_groupby_years(df, region, examination_type):
    """Aggregate by month for the line chart (region or hospitals).

    Args:
        df (pd.DataFrame): Source dataset.
        region (str | None): Selected region code or None.
        examination_type (str): Wait-time column name.

    Returns:
        pd.DataFrame: Time-series aggregated dataframe.
    """
    # groups by region or hospital and total months. Used for line chart
    if region is None:
        df = (
            df.groupby(['Institutionsejer', 'Indberetningsdato'], as_index=False)
            .agg({examination_type: 'mean'})
        )
    elif region in regions:
        df = (
            df.groupby(['Sundhedsinstitution', 'Indberetningsdato'], as_index=False)
            .agg({examination_type: 'mean'})
        )
    df[examination_type] = df[examination_type].round(0).astype(int)
        
    return df


def clicked_map(df, clickData_map):
    """Filter dataframe to the region clicked on the map.

    Args:
        df (pd.DataFrame): Source dataset.
        clickData_map (dict): Plotly clickData from the map.

    Returns:
        tuple: (filtered_df, region_code)
    """
    region_code = clickData_map['points'][0].get('location', None)
    return df[df['Regionskode'] == region_code], region_code

def clicked_bar(df, clickData_bar):
    """Filter dataframe to the region clicked on the bar chart.

    Args:
        df (pd.DataFrame): Source dataset.
        clickData_bar (dict): Plotly clickData from the bar chart.

    Returns:
        tuple: (filtered_df, region_code)
    """
    region_code = clickData_bar['points'][0].get('x', None)
    return df[df['Regionskode'] == region_code], region_code

def clicked_region(df, region, clickData_map, clickData_bar, triggered_id):
    """Derive current region from the latest click (map or bar).

    Args:
        df (pd.DataFrame): Source dataset.
        region (str | None): Current region code.
        clickData_map (dict | None): Map clickData.
        clickData_bar (dict | None): Bar chart clickData.
        triggered_id (str): ID of the triggering component.

    Returns:
        tuple: (possibly filtered df, region code or None)
    """
    if triggered_id == 'map' and clickData_map is not None:
        disabled = clickData_map['points'][0].get('customdata', None)
        if disabled == 'disabled':
            region = None
        else:
            df, region =  clicked_map(df, clickData_map)
    if triggered_id == 'bar_chart' and clickData_bar is not None:
        df, region = clicked_bar(df, clickData_bar)
    return df, region

def clicked_hospital(df, hospital, clickData_map, clickData_bar, triggered_id):
    """Pick the selected hospital from the last click.

    Args:
        df (pd.DataFrame): Source dataset.
        hospital (str | None): Current hospital selection.
        clickData_map (dict | None): Map clickData.
        clickData_bar (dict | None): Bar chart clickData.
        triggered_id (str): ID of the triggering component.

    Returns:
        str: Hospital name (or fallback message).
    """
    if triggered_id == 'map' and clickData_map is not None:
        hospital = clickData_map['points'][0].get('customdata', None)
    elif triggered_id == 'bar_chart' and clickData_bar is not None:
        hospital = clickData_bar['points'][0].get('x', None)
    else:
        hospital = "ERROR ON HOSPITAL"
    return hospital

def info_box_text(df_view, region, hospital, full_df):
    """Build the info panel content based on selection.

    Args:
        df_view (pd.DataFrame): Data for the current view.
        region (str | None): Selected region code.
        hospital (str | None): Selected hospital.
        full_df (pd.DataFrame): Full dataset for counts.

    Returns:
        dash.html.Div: Renderable info box component.
    """
    if region in regions:
        region_name = df_view['Institutionsejer'].unique()[0]
        n_hospitals = full_df[full_df['Regionskode'] == region]['Sundhedsinstitution'].nunique()
        n_hospitals_offering = df_view['Sundhedsinstitution'].nunique()

        #finds lowest wait time hospital and wait time
        idx_min = df_view.iloc[:, 4].idxmin()
        lowest_hospital = df_view.iloc[idx_min, 1]
        lowest_wait = df_view.iloc[idx_min, 4]

        #finds heighest wait time hospital and wait time
        idx_max = df_view.iloc[:, 4].idxmax()
        highest_hospital = df_view.iloc[idx_max, 1]
        highest_wait = df_view.iloc[idx_max, 4]

        if hospital is not None:
            city_code = f"{df_view['B_By'].iloc[0]}, {df_view['B_Postnummer'].iloc[0]}"
            address = f"{df_view['Besoegsadresse'].iloc[0]}"
            phone = f"{df_view['tlf'].iloc[0]}"
            page = f"{df_view['hjemmeside'].iloc[0]}"

    if region is None:
        return html.Div([
            html.Div("Introduktion til dashboard", className="header-bold"),
            html.Ul([
                html.Li("Vælg eller søg efter behandling"),
                html.Li("Vælg undersøgelse eller behandlingstype"),
                html.Li("Klik på kort for at zoome på region og se hospitaler"),
                html.Li("Klik på hospital for at få kontaktinfo"),
                html.Li("Se historisk data for ventetider, ved at klikke på grafen nederst"),
                html.Li("Dette vil så vises på kort og søjlediagram")
            ])
        ])
    elif region in regions and hospital is None:
        return html.Div([
            html.Div(f"{region_name}", className="header-bold"),
            html.Div(f"Hospitaler i region: {n_hospitals}"),
            html.Div(f"Hospitaler med valgte behandling: {n_hospitals_offering}"),
            html.Div("Laveste ventetid:", className="subheader-bold"),
            html.Div(f"{lowest_hospital}: {round(lowest_wait)} uger"),
            html.Div("Længste ventetid:", className="subheader-bold"),
            html.Div(f"{highest_hospital}: {round(highest_wait)} uger"),
            html.Br(),
            html.Div("Intet hospital valgt", className="subheader-bold"),
            html.Div("Klik på et hospital for kontaktinfo")
        ])
    else:
        return html.Div([
            html.Div(f"{region_name}", className="header-bold"),
            html.Div(f"Hospitaler i regionen: {n_hospitals}"),
            html.Div(f"Hospitaler med valgte behandling: {n_hospitals_offering}"),
            html.Div("Laveste ventetid:", className="subheader-bold"),
            html.Div(f"{lowest_hospital}: {round(lowest_wait)} uger"),
            html.Div("Længste ventetid:", className="subheader-bold"),
            html.Div(f"{highest_hospital}: {round(highest_wait)} uger"),
            html.Br(),
            html.Div(hospital, className="header-bold"),
            html.Div(city_code),
            html.Div(address),
            html.Div(phone),
            html.A("Besøg hjemmeside", href=page, target="_blank",
                   style={"color": "blue", "textDecoration": "underline"}),
        ])
