from fastapi import FastAPI

from apis.mock_cdp_server import router as cdp_router
from apis.mock_disruption_server import router as disruption_router
from apis.mock_flight_server import router as flight_router

app = FastAPI(title="Unified Mock APIs")

app.include_router(cdp_router)
app.include_router(disruption_router)
app.include_router(flight_router)


@app.get("/health")
def health():
	return {"status": "ok"}


# Run individually

# python -m uvicorn apis.mock_cdp_server:app --host 0.0.0.0 --port 8002 --reload
# python -m uvicorn apis.mock_disruption_server:app --host 0.0.0.0 --port 8003 --reload
# python -m uvicorn apis.mock_flight_server:app --host 0.0.0.0 --port 8001 --reload

# Run all APIs together

# python -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload