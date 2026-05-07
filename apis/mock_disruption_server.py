from fastapi import APIRouter, FastAPI, HTTPException
from dotenv import load_dotenv
from pymongo import MongoClient
from config.cosmos_data_fetcher import COSMOS_DB_URI, COSMOS_DB_NAME

load_dotenv()

router = APIRouter()
app = FastAPI(title="Disruption Mock API")

# Cosmos DB collection name for disruption events
DISRUPTION_COLLECTION = "dis_data"


def _get_collection():
    """Connect to Cosmos DB and return the disruption_data collection"""
    client = MongoClient(COSMOS_DB_URI, serverSelectionTimeoutMS=5000)
    db = client[COSMOS_DB_NAME]
    return client, db[DISRUPTION_COLLECTION]


def _fetch_latest_event_for_pnr(collection, pnr: str):
    """
    Fetch the latest disruption event for a given PNR.
    Data is nested under data.disruptions[] array.
    """
    # Try nested data.disruptions[] structure (as seen in Compass)
    pipeline = [
        {
            "$match": {
                "data.disruptions": {"$elemMatch": {"pnr": pnr}}
            }
        },
        {"$unwind": "$data.disruptions"},
        {"$match": {"data.disruptions.pnr": pnr}},
        {"$replaceRoot": {"newRoot": "$data.disruptions"}},
        {"$sort": {"event_timestamp": -1}},
        {"$limit": 1},
    ]
    results = list(collection.aggregate(pipeline))
    if results:
        return results[0]

    # Fallback: direct top-level document
    direct_doc = collection.find_one(
        {"pnr": pnr},
        {"_id": 0},
        sort=[("event_timestamp", -1)],
    )
    if direct_doc:
        return direct_doc

    # Fallback: content.extracted_data[] nested structure
    pipeline_extracted = [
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
    nested_docs = list(collection.aggregate(pipeline_extracted))
    if nested_docs:
        return nested_docs[0]

    return None


@router.get("/disruptions/flight/{segkey}")
def get_passengers_by_segkey(segkey: str):
    client = None
    try:
        client, collection = _get_collection()

        # Primary: query nested data.disruptions[] array (structure seen in MongoDB Compass)
        pipeline = [
            {
                "$match": {
                    "data.disruptions": {
                        "$elemMatch": {"segkey": segkey}
                    }
                }
            },
            {"$unwind": "$data.disruptions"},
            {"$match": {"data.disruptions.segkey": segkey}},
            {
                "$project": {
                    "_id": 0,
                    "pnr": "$data.disruptions.pnr",
                    "user_info": "$data.disruptions.user_info",
                }
            },
        ]
        nested_docs = list(collection.aggregate(pipeline))

        # Fallback: direct top-level documents
        direct_docs = list(
            collection.find(
                {"segkey": segkey},
                {"_id": 0, "pnr": 1, "user_info": 1},
            )
        )

        # Fallback: content.extracted_data[] nested structure
        pipeline_extracted = [
            {
                "$match": {
                    "content.extracted_data": {
                        "$elemMatch": {"segkey": segkey}
                    }
                }
            },
            {"$unwind": "$content.extracted_data"},
            {"$match": {"content.extracted_data.segkey": segkey}},
            {
                "$project": {
                    "_id": 0,
                    "pnr": "$content.extracted_data.pnr",
                    "user_info": "$content.extracted_data.user_info",
                }
            },
        ]
        extracted_docs = list(collection.aggregate(pipeline_extracted))

        all_docs = nested_docs + direct_docs + extracted_docs

        if not all_docs:
            raise HTTPException(
                status_code=404,
                detail=f"No passengers found for segkey: {segkey}",
            )

        passengers = [
            {
                "pnr": doc.get("pnr"),
                "last_name": doc.get("user_info", {}).get("USR_LASTNAME"),
            }
            for doc in all_docs
            if doc.get("pnr") and doc.get("user_info", {}).get("USR_LASTNAME")
        ]

        return {
            "segkey": segkey,
            "count": len(passengers),
            "passengers": passengers,
        }

    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Cosmos DB fetch failed: {exc}")
    finally:
        if client:
            client.close()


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


app.include_router(router)