import requests
from config.settings import (
    CDP_API_BASE_URL,
    CDP_API_KEY,
    TIMEOUT
)


def _headers():
    return {
        "Authorization": f"Bearer {CDP_API_KEY}",
        "Content-Type": "application/json"
    }


def find_users(last_name: str, email_or_phone: str):

    payload = {
        "last_name": last_name,
        "email_or_phone": email_or_phone
    }

    response = requests.post(
        f"{CDP_API_BASE_URL}/cdp/user-lookup",
        headers=_headers(),
        json=payload,
        timeout=TIMEOUT
    )

    response.raise_for_status()

    data = response.json()

    if "error" in data:
        raise Exception(data["error"]["message"])

    return data["users"]
