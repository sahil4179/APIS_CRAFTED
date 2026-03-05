"""
Flight Mock API — reads data from Cosmos DB via cosmos_data_fetcher.
"""

from __future__ import annotations

from fastapi import FastAPI, HTTPException , APIRouter
from pydantic import BaseModel
from dotenv import load_dotenv

from config.cosmos_data_fetcher import (
    normalize_key,
    load_flights,
    load_seatmaps,
    recompute_seatmap_availability,
)

load_dotenv()

app = FastAPI(title="Flight Mock API")
router = APIRouter() 

class FlightSearchRequest(BaseModel):
    segKey: str


@router.post("/flight-search")
def flight_search(req: FlightSearchRequest):
    """Search for a flight using segKey."""
    try:
        all_flights = load_flights()
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))

    filtered = [
        f for f in all_flights
        if normalize_key(f.get("segKey")) == normalize_key(req.segKey)
    ]
    return {"flights": filtered}


@router.get("/seat-map/{seg_key}")
def seat_map(seg_key: str):
    """Return seat map for a flight using segKey."""
    try:
        by_seg, by_route = load_seatmaps()
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))

    # 1. Try explicit segKey match
    sm = by_seg.get(normalize_key(seg_key))

    # 2. Fallback to route-based match
    if not sm:
        try:
            all_flights = load_flights()
        except Exception as exc:
            raise HTTPException(status_code=500, detail=str(exc))

        flight = next(
            (f for f in all_flights if normalize_key(f.get("segKey")) == normalize_key(seg_key)),
            None,
        )
        if not flight:
            raise HTTPException(status_code=404, detail="Flight not found")

        route_key = f"{flight.get('_trip_origin')}->{flight.get('_trip_destination')}".upper()
        sm = by_route.get(route_key)

        if not sm:
            raise HTTPException(
                status_code=404,
                detail=f"No seat map for route {route_key} or flight {seg_key}",
            )

    return {"data": {"seatMaps": [{"seatMap": recompute_seatmap_availability(sm)}]}}