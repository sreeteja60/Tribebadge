"""Minimal Printrove API client using only the Python standard library."""

import json
import os
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


API_BASE = "https://api.printrove.com/api/external"


class PrintroveError(RuntimeError):
    """A safe, user-facing Printrove connection error."""


def _request(path, method="GET", payload=None, token=None):
    headers = {"Accept": "application/json"}
    data = None
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"
    if token:
        headers["Authorization"] = f"Bearer {token}"

    request = Request(f"{API_BASE}{path}", data=data, headers=headers, method=method)
    try:
        with urlopen(request, timeout=20) as response:
            return json.loads(response.read().decode("utf-8"))
    except HTTPError as error:
        if error.code in (401, 403):
            raise PrintroveError("Printrove rejected the login details.") from error
        raise PrintroveError(f"Printrove API returned HTTP {error.code}.") from error
    except URLError as error:
        raise PrintroveError("Could not reach Printrove. Check your internet connection.") from error


def _find_token(data):
    if isinstance(data, dict):
        for key in ("token", "access_token"):
            if isinstance(data.get(key), str):
                return data[key]
        for value in data.values():
            token = _find_token(value)
            if token:
                return token
    return None


def test_connection():
    """Authenticate and read the Printrove catalog without changing remote data."""
    token = authenticate()
    categories = _request("/categories", token=token)
    return len(_record_list(categories))


def authenticate():
    """Return a short-lived Printrove bearer token without exposing it to the UI."""
    email = os.environ.get("TRIBEBADGE_PRINTROVE_EMAIL")
    password = os.environ.get("TRIBEBADGE_PRINTROVE_PASSWORD")
    if not email or not password:
        raise PrintroveError("Printrove credentials are not configured in this session.")

    token_response = _request(
        "/token", method="POST", payload={"email": email, "password": password}
    )
    token = _find_token(token_response)
    if not token:
        raise PrintroveError("Printrove did not return an authentication token.")
    return token


def _record_list(data):
    """Find the list of records in common Printrove API response shapes."""
    if isinstance(data, list):
        return data
    if not isinstance(data, dict):
        return []
    for key in ("data", "categories", "products", "results"):
        records = _record_list(data.get(key))
        if records:
            return records
    return []


def load_catalog(output_path):
    """Save a read-only Printrove catalog snapshot for product configuration."""
    token = authenticate()
    category_response = _request("/categories", token=token)
    categories = _record_list(category_response)
    catalog = {
        "fetched_at": datetime.now(timezone.utc).isoformat(),
        "categories_response": category_response,
        "category_products": {},
    }

    for category in categories:
        if not isinstance(category, dict):
            continue
        category_id = category.get("id") or category.get("category_id")
        if category_id is None:
            continue
        catalog["category_products"][str(category_id)] = _request(
            f"/categories/{category_id}", token=token
        )

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as file:
        json.dump(catalog, file, indent=2)
    return len(categories), output_path
