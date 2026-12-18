"""T5–T6: tracking events and delivery metrics."""
from __future__ import annotations

import pandas as pd
import json
import pathlib

from .parsing import parse_datetime

def read_events(folder) -> tuple[pd.DataFrame, dict]:
    """T5. Read every *.jsonl file in folder -> (events DataFrame, stats dict)."""
    folder = pathlib.Path(folder)
    files = sorted(folder.glob("*.jsonl"))


    lines = 0
    bad_lines = 0
    duplicates = 0
    events = []
    seen = set()
    fields = ['event_id', 'shipment_id', 'type', 'ts']

    for file in files:
        text = file.read_text(encoding="utf-8")
        for line in text.splitlines():
            if(line.strip() == ""):
                continue
            lines+=1
            try:
                obj = json.loads(line)
            except ValueError:
                bad_lines += 1
                continue
            if(not isinstance(obj,dict)):
                bad_lines += 1
                continue

            # for empty or none fields 
            ok = True
            for field in fields:
                value = obj.get(field)
                if(value is None or str(value).strip() == ""):
                    ok = False
            if(not ok):
                bad_lines += 1 
                continue
            try:
                ts = parse_datetime(obj["ts"])
            except ValueError:
                bad_lines += 1 
                continue

            # duplicates
            if(obj['event_id'] in seen):
                duplicates += 1
                continue
            seen.add(obj['event_id'])
            # events
            events.append(
                {
                    "event_id":obj['event_id'],
                    "shipment_id":obj['shipment_id'],
                    "type":obj['type'],
                    "ts":ts,
                }
            )
    # df and stats
    event_df = pd.DataFrame(events,columns=['event_id', 'shipment_id', 'type', 'ts'])\
            .sort_values(["ts", "event_id"])\
            .reset_index(drop = True)
    stats = {
        "files" : len(files),
        "lines" : lines,
        "bad_lines" : bad_lines,
        "duplicates" : duplicates,
        "events" : len(event_df) 
    }
    return event_df, stats 


def delivery_metrics(clean: pd.DataFrame, events: pd.DataFrame) -> pd.DataFrame:
    """T6. One row per clean shipment: shipment_id, delivered_at, transit_hours, on_time."""
    raise NotImplementedError
