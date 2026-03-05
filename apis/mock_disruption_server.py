from fastapi import APIRouter, FastAPI, HTTPException
from dotenv import load_dotenv
from pymongo import MongoClient
from config.cosmos_data_fetcher import COSMOS_DB_URI, COSMOS_DB_NAME

load_dotenv()

router = APIRouter()

app = FastAPI(title="Disruption Mock API")
app.include_router(router)

# Cosmos DB collection name for disruption events
DISRUPTION_COLLECTION = "disruption_data"


def _get_collection():
    """Connect to Cosmos DB and return the disruption_data collection"""
    client = MongoClient(COSMOS_DB_URI, serverSelectionTimeoutMS=5000)
    db = client[COSMOS_DB_NAME]
    return client, db[DISRUPTION_COLLECTION]


def _fetch_latest_event_for_pnr(collection, pnr: str):
    direct_doc = collection.find_one(
        {"pnr": pnr},
        {"_id": 0},
        sort=[("event_timestamp", -1)],
    )
    if direct_doc:
        return direct_doc

    pipeline = [
        {
            "$match": {
                "content.extracted_data": {"$elemMatch": {"pnr": pnr}}
            }
        },
        {"$unwind": "$content.extracted_data"},
        {"$match": {"content.extracted_data.pnr": pnr}},
        {"$replaceRoot": {"newRoot": "$content.extracted_data"}},
        {"$sort": {"event_timestamp": -1}},
        {"$limit": 1},
    ]
    nested_docs = list(collection.aggregate(pipeline))
    if nested_docs:
        return nested_docs[0]

    return None


@router.get("/disruptions/{pnr}")
def get_disruption(pnr: str):
    client = None
    try:
        client, collection = _get_collection()
        event = _fetch_latest_event_for_pnr(collection, pnr)

        if not event:
            raise HTTPException(status_code=404, detail="Event not found")

        return {"event": event}
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Cosmos DB fetch failed: {exc}")
    finally:
        if client:
            client.close()
