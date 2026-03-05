"""Cosmos-backed data access for flight search and seat map lookup."""

from __future__ import annotations

from config.cosmos_data_fetcher import (
    normalize_key,
    load_flights,
    load_seatmaps,
)

_ALLOWED_SEAT_TYPE_CODES = {"WINDOW", "AISLE", "LEGROOM", "XL", "STRETCH"}


# ---------------------------------------------------------------------------
# Internal Helpers
# ---------------------------------------------------------------------------

def _extract_available_seats(seat_map_entries: list[dict], seg_key: str) -> list[dict]:
    """Return deduplicated available seats from a list of seatMap entries."""
    normalized = normalize_key(seg_key)
    matched = [
        sm for sm in seat_map_entries
        if normalize_key(sm.get("segKey")) == normalized
    ] or seat_map_entries  # fallback to all entries if no segKey match

    seats: dict[str, dict] = {}
    for sm in matched:
        seat_map = sm.get("seatMap", {})
        for deck in seat_map.get("decks", {}).values():
            for cabin in deck.get("compartments", {}).values():
                for seat in cabin.get("units", []):
                    if not (bool(seat.get("assignable")) and int(seat.get("availability", 0) or 0) > 0):
                        continue
                    key = f"{seat.get('designator')}-{seat.get('travelClassCode')}"
                    if key not in seats:
                        seats[key] = {
                            "seat_number": seat.get("designator"),
                            "travel_class": seat.get("travelClassCode"),
                            "availability": seat.get("availability"),
                            "seat_type": [
                                prop.get("code")
                                for prop in seat.get("properties", [])
                                if prop.get("code") in _ALLOWED_SEAT_TYPE_CODES
                            ],
                        }
    return list(seats.values())


def _resolve_seg_key(flight_uid: str, flights: list[dict]) -> str:
    """Resolve a flight_uid or segKey to a normalized segKey string."""
    # Direct segKey match
    if any(normalize_key(f.get("segKey")) == normalize_key(flight_uid) for f in flights):
        return flight_uid

    # flight_uid match → extract its segKey
    matched = next((f for f in flights if (f.get("flight_uid") or "") == flight_uid), None)
    return (matched or {}).get("segKey") or flight_uid


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def search_flights(event: dict) -> list[dict]:
    """
    Search flights from Cosmos DB using original_flight.segKey.

    Args:
        event: dict with key "original_flight" containing a "segKey" field.

    Returns:
        List with the first matching flight, or empty list if not found.
    """
    seg_key = (event.get("original_flight") or {}).get("segKey")
    if not seg_key:
        raise Exception("segKey is required for flight search")

    flights = load_flights()
    filtered = [
        f for f in flights
        if normalize_key(f.get("segKey")) == normalize_key(seg_key)
    ]
    return [filtered[0]] if filtered else []


def get_seat_map(flight_uid: str) -> list[dict]:
    """
    Fetch available seats from Cosmos DB for a given flight_uid or segKey.

    Args:
        flight_uid: A journey key, segKey, or flight UID string.

    Returns:
        List of available seat dicts.

    Raises:
        Exception: If the flight is not found.
    """
    flights = load_flights()

    flight_exists = any(
        normalize_key(f.get("segKey")) == normalize_key(flight_uid)
        or (f.get("flight_uid") or "") == flight_uid
        for f in flights
    )
    if not flight_exists:
        raise Exception("Flight not found")

    seg_key = _resolve_seg_key(flight_uid, flights)

    # load_seatmaps returns (by_seg, by_route); we need the raw entries for seat extraction
    by_seg, _ = load_seatmaps()

    # Reconstruct entries list for _extract_available_seats
    seat_map_entries = [
        {"segKey": k, "seatMap": v} for k, v in by_seg.items()
    ]
    return _extract_available_seats(seat_map_entries, seg_key)