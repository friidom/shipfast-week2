"""T7: client for the ShipFast partner API (mock_api/server.py)."""
from __future__ import annotations

import datetime as dt
import time

import requests


class ApiError(Exception):
    """Raised for API failures. `status` is the HTTP status code, or None for a timeout/connection error."""

    def __init__(self, status, message=""):
        super().__init__(f"API error {status}: {message}")
        self.status = status


class ApiClient:
    def __init__(self, base_url, api_key, timeout=2.0, max_retries=4, backoff=0.5, sleep=time.sleep):
        self.base_url = base_url
        self.api_key = api_key
        self.timeout = timeout
        self.max_retries = max_retries
        self.backoff = backoff
        self.sleep = sleep
        self.cache = {}

    def get_json(self, path, params=None):
        status = None
        for attempt in range(self.max_retries + 1):
            if attempt > 0: self.sleep(wait)
            wait = self.backoff * 2 ** attempt
            try:
                r = requests.get(self.base_url + path , headers={"X-API-Key" : self.api_key}, params=params, timeout=self.timeout)
            except (requests.exceptions.Timeout, requests.exceptions.ConnectionError):
                status = None
                continue
            status = r.status_code
            if (status == 200):
                return r.json()
            if(status not in (429, 500, 502, 503, 504)):
                raise ApiError(status)
            # retry
            retry_after = r.headers.get("Retry-After")
            if retry_after is not None:
                wait = float(retry_after)
        raise ApiError(status)

    def get_rates(self, day):
        if day in self.cache:
            return self.cache[day]
        for back in range(8):
            d = day - dt.timedelta(days=back)
            try:
                data = self.get_json("/rates", {"date": d.isoformat()})
            except ApiError as e:
                if e.status == 404:
                    continue
                raise
            self.cache[day] = data["rates"]
            return data["rates"]
        raise ApiError(404)

    def get_rate(self, day, currency):
        if(currency == "USD"): return 1.0;
        return float(self.get_rates(day)[currency])

    def get_all_customers(self):
        customers = []
        page = 1
        while page is not None:
            data = self.get_json("/customers", {"page": page})
            for item in data["items"]:
                customers.append(item)
            page = data["next_page"]
        return customers
