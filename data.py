import json
import pandas as pd

CSV_PATH = "parsed_data.csv"
GEOJSON_PATH = "dk.json"
DATE_COL = "Indberetningsdato"
DATE_FMT = "%Y-%m"

df = pd.read_csv(CSV_PATH, encoding="utf-8")
df[DATE_COL] = pd.to_datetime(df[DATE_COL], format=DATE_FMT)

regions = df["Regionskode"].unique()

def get_geojson(path: str = GEOJSON_PATH):
    """Load and return GeoJSON data from file.

    Args:
        path (str): Path to the GeoJSON file.

    Returns:
        dict: Parsed GeoJSON content.
    """
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)

def get_treatments(dataframe: pd.DataFrame):
    """Build a list of treatment options for dropdowns.

    Args:
        dataframe (pd.DataFrame): Dataset containing 'Behandlingsnavn'.

    Returns:
        list[dict]: Dropdown option items with label/value pairs.
    """
    items = [{'label': 'Alle behandlinger (AVG)', 'value': 'All treatments'}]
    for treatment in sorted(dataframe['Behandlingsnavn'].unique()):
        items.append({'label': treatment, 'value': treatment})
    return items
