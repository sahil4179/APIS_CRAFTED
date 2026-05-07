"""
Flight Mock API — reads data from Cosmos DB via cosmos_data_fetcher.
"""

from __future__ import annotations

from fastapi import FastAPI, HTTPException , APIRouter
from pydantic import BaseModel
from dotenv import load_dotenv

from config.cosmos_data_fetcher import (
    normalize_key,
    load_flights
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

app.include_router(router)