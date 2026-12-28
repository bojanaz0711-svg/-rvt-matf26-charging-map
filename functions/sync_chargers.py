import json
import os
import urllib.parse
import urllib.request
from decimal import Decimal

from functions.db import table
from functions.towns import town_from_address

OCM_URL = "https://api.openchargemap.io/v3/poi"


def fetch_chargers():
    """Downloads every charger in Serbia from Open Charge Map, as a list of dicts."""
    params = {"key": os.environ["OCM_API_KEY"],"countrycode": "RS","maxresults":200,"compact":"true","verbose":"false"}
    request = urllib.request.Request(f"{OCM_URL}?{urllib.parse.urlencode(params)}",headers={"User-Agent": "matf26-charging-map"})
    with urllib.request.urlopen(request) as response:
        return json.load(response)


def to_item(charger):
    """One OCM charger (see docs/ocm-primer.json) -> one item for our DynamoDB table."""
    address = charger["AddressInfo"]
    town = town_from_address(address)

    item = {
        "town": town,
        "chargerId" : str(charger["ID"]),
        "townRaw": address.get("Town") or "",
        "title": address.get("Title") or "",
        "addressLine1": address.get("AddressLine1") or "",
        "postcode": address.get("Postcode") or "",
        "latitude": Decimal(str(address["Latitude"])),
        "longitude": Decimal(str(address["Longitude"])),
        "numberOfPoints": charger.get("NumberOfPoints") or 0,
        "isRecentlyVerified": bool(charger.get("IsRecentlyVerified")),
    }

    return {key: value for key, value in item.items() if value not in [None,""]}

def handler(event, context):
    items = [to_item(charger) for charger in fetch_chargers()]
    with table.batch_writer() as batch:
        for item in items:
            batch.put_item(Item=item)
    print(f"Written {len(items)} chargers")
    return {"Written": len(items)}
