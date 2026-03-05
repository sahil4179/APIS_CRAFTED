# import os
# from dotenv import load_dotenv

# load_dotenv()

# from config.cosmos_data_fetcher import (
#     COSMOS_DB_URI,
#     COSMOS_DB_NAME,
#     fetch_api_settings,
# )

# __all__ = [
#     "COSMOS_DB_URI",
#     "COSMOS_DB_NAME",
# ]

# COLLECTION_NAME = "templates"

# _api_cfg = fetch_api_settings()

# AIRLINE_API_BASE_URL  = _api_cfg.get("airline_api_url")  
# AIRLINE_API_KEY       = _api_cfg.get("airline_api_key")   
# CDP_API_BASE_URL      = _api_cfg.get("cdp_api_url")        
# CDP_API_KEY           = _api_cfg.get("cdp_api_key")        

# DISRUPTION_API_BASE_URL = _api_cfg.get("disruption_api_url")
# DISRUPTION_API_KEY      = _api_cfg.get("disruption_api_key")

# TIMEOUT = int(os.getenv("TIMEOUT", 30))

