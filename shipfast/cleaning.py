"""T4: shipment cleaning."""
from __future__ import annotations

import json
import pathlib

import pandas as pd

from .parsing import normalize_phone, parse_amount, parse_date, parse_datetime, parse_weight  # noqa: F401

CLEAN_COLUMNS = ["shipment_id", "customer_phone", "carrier_code", "origin_city", "dest_city", "created_at",
                 "promised_date", "weight_kg", "cost", "currency", "status", "updated_at"]


def load_reference(data_dir) -> tuple[list[dict], dict]:
    """Given: returns (carriers, cities) from carriers.json and cities.json."""
    d = pathlib.Path(data_dir)
    carriers = json.loads((d / "carriers.json").read_text(encoding="utf-8"))["carriers"]
    cities = json.loads((d / "cities.json").read_text(encoding="utf-8"))
    return carriers, cities


def read_shipments(path) -> pd.DataFrame:
    """Given: every column as a string, empty cells as "" (not NaN)."""
    return pd.read_csv(path, dtype=str, keep_default_na=False, encoding="utf-8")


def clean_shipments(raw: pd.DataFrame, carriers: list[dict], cities: dict) -> tuple[pd.DataFrame, pd.DataFrame]:
    """T4. Returns (clean, rejects). See TASKS.md for the exact rules, columns and order."""
    
    # lookups  *************
    statuses = ['created', 'in_transit', 'delivered', 'cancelled', 'lost']
    # codes
    codes = []
    for carrier in carriers:
        codes.append(carrier["code"])

    # cities
    city_names = {}
    for name, aliases in cities.items():
        city_names[name.casefold()] = name 
        for alias in aliases:
            city_names[alias.casefold()] = name

    # end lookups *************

    # step 1
    ids = raw["shipment_id"].str.strip()
    with_id = raw[ids != ""].copy()
    with_id["shipment_id"] = with_id["shipment_id"].str.strip() # replace old ids with new clean ones(without spaces around)
    without_id = raw[ids == ""]

    # step 2
    by_time = with_id.sort_values("updated_at", kind='stable')
    latest = by_time.drop_duplicates("shipment_id", keep='last')

    # rejects
    rejects = []
    clean = []
    # step 3
    for index, row in without_id.iterrows():
        rejects.append({"row" : index + 1, "shipment_id" : "", "reason" : "MISSING_ID"})


    for index,row in latest.iterrows():
        # 3.1
        try:
            created = parse_datetime(row['created_at'])
            promised_date = parse_date(row['promised_date'])
        except ValueError:
            rejects.append({"row" : index + 1, "shipment_id" : row['shipment_id'], "reason" : "BAD_DATE"})
            continue
        if(created is None):
            rejects.append({"row" : index + 1, "shipment_id" : row['shipment_id'], "reason" : "BAD_DATE"})
            continue

        # 3.2 
        try:
            weight = parse_weight(row['weight_kg'])
        except ValueError:
            rejects.append({"row" : index + 1, "shipment_id" : row['shipment_id'], "reason" : "BAD_WEIGHT"})
            continue
        if(weight is None or weight <= 0):
            rejects.append({"row" : index + 1, "shipment_id" : row['shipment_id'], "reason" : "BAD_WEIGHT"})
            continue

        # 3.3
        try:
            cost = parse_amount(row['cost'])
        except ValueError:
            rejects.append({"row" : index + 1, "shipment_id" : row['shipment_id'], "reason" : "BAD_COST"})
            continue
        if(cost is None or cost <= 0):
            rejects.append({"row" : index + 1, "shipment_id" : row['shipment_id'], "reason" : "BAD_COST"})
            continue

        # 3.4
        carrier= row['carrier_code'].strip().upper()
        if( carrier not in codes):
            rejects.append({"row" : index + 1, "shipment_id" : row['shipment_id'], "reason" : "UNKNOWN_CARRIER"})
            continue

        # 3.5
        origin = row['origin_city'].strip().casefold()
        dest = row['dest_city'].strip().casefold()
        if(origin not in city_names or dest not in city_names):
            rejects.append({"row" : index + 1, "shipment_id" : row['shipment_id'], "reason" : "UNKNOWN_CITY"})
            continue

        # 3.6
        status = row['status'].strip().lower().replace("-","_").replace(" ", "_")
        if(status == "canceled"):
            status = "cancelled"
        if(status not in statuses):
            rejects.append({"row" : index + 1, "shipment_id" : row['shipment_id'], "reason" : "BAD_STATUS"})
            continue

        # clean 
        clean.append({
            "shipment_id" : row['shipment_id'],
            "customer_phone" : normalize_phone(row['customer_phone']),
            "carrier_code" : carrier,
            "origin_city" : city_names[origin],
            "dest_city" : city_names[dest],
            "created_at" : created,
            "promised_date" : promised_date,
            "weight_kg" : weight,
            "cost" : cost,
            "currency" : row['currency'].strip().upper(),
            "status" : status,
            "updated_at" : parse_datetime(row['updated_at'])
        })


    # clean DF
    clean_df = pd.DataFrame(clean, columns=CLEAN_COLUMNS, dtype=object).sort_values("shipment_id").reset_index(drop=True)
    # rejects DF
    rejects_df = pd.DataFrame(rejects, columns=["row", "shipment_id", "reason"]).sort_values("row").reset_index(drop=True)

    return clean_df, rejects_df;


