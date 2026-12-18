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
    # TODO: the same URL you called with curl: key, countrycode, maxresults, compact, verbose.
    #       The key comes from os.environ["OCM_API_KEY"], never write it into the code.
    # TODO: download it with urllib.request and return json.load(response)
    params = {"key": os.environ["OCM_API_KEY"],"countrycode": "RS","maxresults":200,"compact":"true","verbose":"false"}
    request = urllib.request.Request(f"{OCM_URL}?{urllib.parse.urlencode(params)}",headers={"User-Agent": "matf26-charging-map"})
    with urllib.request.urlopen(request) as response:
        return json.load(response)


def to_item(charger):
    """One OCM charger (see docs/ocm-primer.json) -> one item for our DynamoDB table."""
    # TODO: keep only what the page needs ("Prikaz na mapi" in projekat.pdf):
    #       chargerId (the primary key, a string), town (town_from_address, for searching), townRaw (as OCM wrote it),
    #       title, addressLine1, postcode, latitude, longitude, numberOfPoints, isRecentlyVerified
    # Hint: boto3 refuses Python floats; DynamoDB numbers must be Decimal(str(value)).
    # Hint: DynamoDB refuses an empty string as an index key.
    
    address = charger["AdressInfo"]
    town = town_from_address(address)

    item = {
        "chargerId" : str(charger["ID"]),
        "townRaw": address.get("Town") or "",
        "title": address.get("Title") or "",
        "addressLine1": address.get("AddressLine1") or "",
        "postcode": address.get("Postcode") or "",
        "latitude": Decimal(str(address["Latitude"])),
        "longtitude": Decimal(str(address["Longtitude"])),
        "nubmerOfPoints": charger.get("NumberOfPoints") or 0,
        "isRecentlyVerified": bool(charger.get("IsRecentlyVerified")),
    }

    if town:
        item["town"] = town
    return item

def handler(event, context):
    # TODO: fetch the chargers, turn each one into an item and write them all into the table.
    #       table.batch_writer() writes many items at once.
    # TODO: return something short to look at in the logs, for example how many chargers were writtenite
    items = [to_item(charger) for charger in fetch_chargers()]
    with table.batch_writer() as batch:
        for item in items:
            batch.put_item(Item=item)
    print(f"Written {len(items)} chargers")
    return {"Written": len(items)}
