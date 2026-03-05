from fastapi import APIRouter, FastAPI
from fastapi import HTTPException
from pydantic import BaseModel
from pymongo import MongoClient
from config.cosmos_data_fetcher import COSMOS_DB_URI, COSMOS_DB_NAME

router = APIRouter()

app = FastAPI(title="CDP Mock API")
app.include_router(router)

CDP_COLLECTION = "cdp_data"


def _get_collection():
    client = MongoClient(COSMOS_DB_URI, serverSelectionTimeoutMS=5000)
    db = client[COSMOS_DB_NAME]
    return client, db[CDP_COLLECTION]


def _extract_records(doc: dict) -> list[dict]:
    records = []

    if doc.get("user_info"):
        records.append(
            {
                "user_info": doc.get("user_info", {}),
                "booking_details": doc.get("booking_details", []),
            }
        )

    extracted = doc.get("content", {}).get("extracted_data", [])
    if isinstance(extracted, list):
        for item in extracted:
            if isinstance(item, dict):
                records.append(
                    {
                        "user_info": item.get("user_info", {}),
                        "booking_details": item.get("booking_details", []),
                    }
                )

    return records


class CDPRequest(BaseModel):
    last_name: str
    email_or_phone: str


@router.post("/cdp/user-lookup")
def user_lookup(req: CDPRequest):
    client = None
    try:
        client, collection = _get_collection()
        docs = list(
            collection.find(
                {},
                {
                    "_id": 0,
                    "user_info": 1,
                    "booking_details": 1,
                    "content.extracted_data": 1,
                },
            )
        )

        users = []
        for doc in docs:
            users.extend(_extract_records(doc))
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail={
                "code": "CDP_FETCH_FAILED",
                "message": "Failed to fetch CDP data from Cosmos DB",
                "reason": str(exc)
            }
        )
    finally:
        if client:
            client.close()

    last_name = req.last_name.strip().lower()
    email_or_phone = req.email_or_phone.strip().lower()

    matches = []

    for user in users:
        user_info = user.get("user_info", {})

        ln = user_info.get("USR_LASTNAME", "").strip().lower()
        ph = str(user_info.get("USR_MOBILE", "")).strip().lower()
        em = user_info.get("USR_EMAIL", "").strip().lower()

        if ln != last_name:
            continue

        if not (email_or_phone == ph or email_or_phone == em):
            continue

        matches.append({
            "user_info": user_info,
            "booking_details": user.get("booking_details", [])
        })

    return {"users": matches}
