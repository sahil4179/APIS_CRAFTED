import requests
from config.settings import (
    DISRUPTION_API_BASE_URL,
    DISRUPTION_API_KEY,
    TIMEOUT
)


def _headers():
    return {
        "Authorization": f"Bearer {DISRUPTION_API_KEY}",
        "Content-Type": "application/json"
    }


def fetch_event_by_pnr(pnr: str):

    response = requests.get(
        f"{DISRUPTION_API_BASE_URL}/disruptions/{pnr}",
        headers=_headers(),
        timeout=TIMEOUT
    )

    if response.status_code == 404:
        return None

    response.raise_for_status()

    data = response.json()

    if "error" in data:
        raise Exception(data["error"]["message"])

    return data.get("event")
