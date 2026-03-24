import os
import requests
import json
from dotenv import load_dotenv

load_dotenv()

api_key = os.getenv("GOVT_DATA_API_KEY")
resource_id = "15560fd4-ca3a-4933-9118-2081d6d3765e" # The ID from the component
url = f"https://api.data.gov.in/resource/{resource_id}"

params = {
    "api-key": api_key,
    "format": "json",
    "limit": 1
}

try:
    response = requests.get(url, params=params)
    print(json.dumps(response.json(), indent=2))
except Exception as e:
    print(f"Error: {e}")
