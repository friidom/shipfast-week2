"""T8: carrier report."""
from __future__ import annotations

import pandas as pd

REPORT_COLUMNS = ["carrier_code", "carrier_name", "shipments", "delivered", "on_time_rate",
                  "avg_transit_hours", "revenue_usd"]


def carrier_report(clean: pd.DataFrame, metrics: pd.DataFrame, carriers: list[dict], get_rate) -> pd.DataFrame:
    """T8. One row per carrier in carriers.json, sorted by carrier_code. get_rate(date, currency) -> float."""
    report = []
    merged = clean.merge(metrics, on="shipment_id" , how="left")
    active = merged[merged['status'] != 'cancelled']

    for carrier in carriers:    
        rows = active[active['carrier_code'] == carrier['code']]
        shipments = len(rows)
        delivered = rows['delivered_at'].notna().sum()

        on_time_rate = None
        avg_transit_hours = None

        on_time = rows['on_time'].dropna()
        transit_hours = rows['transit_hours'].dropna()
        
        if (len(on_time) > 0):
            on_time_rate = round(on_time.sum() / len(on_time) , 4)
        if(len(transit_hours) > 0):
            avg_transit_hours = round( transit_hours.sum() / len(transit_hours), 2)

        revenue = 0.0

        for index,row in rows.iterrows():
            revenue += (float(row['cost']) / get_rate(row['created_at'].date(), row['currency']))

        report.append({
            "carrier_code" : carrier['code'],
            "carrier_name" : carrier['name'],
            "shipments" : shipments,
            "delivered" : delivered,
            "on_time_rate" : on_time_rate,
            "avg_transit_hours" : avg_transit_hours,
            "revenue_usd" : round(revenue,2)
        })
    report_df = pd.DataFrame(report, columns=REPORT_COLUMNS, dtype=object)\
        .sort_values("carrier_code")\
        .reset_index(drop=True)
    return report_df
