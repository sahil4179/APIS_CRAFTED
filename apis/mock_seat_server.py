from fastapi import FastAPI, HTTPException
from config.cosmos_data_fetcher import load_data
import json

app = FastAPI()

# -------------------------------
# Detect seat type
# -------------------------------
def get_seat_type(properties):
    if not properties:
        return "Unknown"

    for prop in properties:
        if prop.get("code") == "WINDOW":
            return "Window"
        if prop.get("code") == "AISLE":
            return "Aisle"
    return "Middle"


# -------------------------------
# Extract seats
# -------------------------------
def extract_seats(seat_map):
    seats = []

    decks = seat_map.get("decks", {})

    for deck in decks.values():
        compartments = deck.get("compartments", {})

        for comp in compartments.values():
            for unit in comp.get("units", []):
                seats.append({
                    "seatNumber": unit.get("designator"),
                    "class": "Business" if unit.get("travelClassCode") == "C" else "Economy",
                    "available": unit.get("availability", 0) > 0,
                    "type": get_seat_type(unit.get("properties", []))
                })

    return seats


# -------------------------------
# MAIN API
# -------------------------------
@app.get("/flight/{segKey}")
def get_flight_details(segKey: str):
    data = load_data()

    try:
        # 🔥 Correct path based on your JSON
        seat_maps = data["data"]["seatMaps"]

        # Loop through flights
        for flight in seat_maps:
            seat_map = flight["seatMap"]

            # Match segKey
            if seat_map.get("segKey", "").strip().upper() == segKey.strip().upper():

                seats = extract_seats(seat_map)

                return {
                    "flightNumber": seat_map.get("flight_number"),
                    "origin": seat_map.get("departureStation"),
                    "destination": seat_map.get("arrivalStation"),
                    "totalSeats": len(seats),
                    "seats": seats
                }

        raise HTTPException(status_code=404, detail="Flight not found")

    except KeyError:
        raise HTTPException(status_code=500, detail="Invalid JSON structure")


