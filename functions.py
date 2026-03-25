import json
import sys
import time
import undetected_chromedriver as uc
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service as ChromeService
from webdriver_manager.chrome import ChromeDriverManager

import pandas as pd
import firebase_admin
from firebase_admin import credentials, firestore
from firebase_admin.firestore import ArrayUnion

PROFILE_DIR = r"C:\Projects\ecommerce-listing-automation\meesho_profile"
def find_sku(file_path: str, sku: str) -> list[dict]:
    """Search for a SKU in any column of the Excel file, case-insensitively.
    Row 1 is used as headers. Returns a list of matching rows as dicts.
    """
    df = pd.read_excel(file_path, header=0, dtype=str)

    sku_lower = sku.strip().lower()
    mask = df.apply(
        lambda col: col.str.strip().str.lower() == sku_lower
    ).any(axis=1)

    matched = df[mask].where(pd.notna(df[mask]), other=None)
    return matched.to_dict(orient="records")

def get_catalog_id(sku: str) -> str:
    file_path = "stock.xlsx"

    # if len(sys.argv) < 2:
    #     sku = input("Enter SKU to search: ").strip()
    # else:
    #     sku = sys.argv[1].strip()

    if not sku:
        print(json.dumps({"error": "No SKU provided."}, indent=2))
        sys.exit(1)

    results = find_sku(file_path, sku)

    if not results:
        print(json.dumps({"sku": sku, "matches_found": 0, "rows": []}, indent=2))
        return ""
    else:
        output = {
            "sku": sku,
            "matches_found": len(results),
            "rows": results,
        }
        catalog_id = results[0].get("CATALOG ID")
        print(catalog_id)
        return str(catalog_id) if catalog_id is not None else ""

def start_driver():
    print("Opening browser...")
    opts = uc.ChromeOptions()
    opts.add_argument(f"--user-data-dir={PROFILE_DIR}")
    opts.add_argument("--window-size=1400,1000")
    opts.add_argument("--start-maximized")
    opts.add_argument("--force-device-scale-factor=0.9")
    return uc.Chrome(version_main=146, service=ChromeService(ChromeDriverManager().install()), options=opts)

def init_firebase():
    cred = credentials.Certificate("firebase_credentials.json")
    if not firebase_admin._apps:
        firebase_admin.initialize_app(cred)
    return firestore.client()

def get_sku_from_firebase(platform=None) -> list[str]:
    db = init_firebase()

    docs = db.collection("out_of_stock").where("status", "==", 0).stream()
    # every document in the collection has a field called "sku"
    skus = []
    for doc in docs:
        data = doc.to_dict()
        sku = data.get("sku")

        if not sku:
            continue

        if platform:
            done_platforms = data.get("done_platforms", [])

            # include only if platform NOT already done
            if platform not in done_platforms:
                skus.append(sku)
        else:
            skus.append(sku)

    return skus

def update_firebase(sku, platform=None):
    db = init_firebase()
    docs = db.collection("out_of_stock").where("sku", "==", sku).stream()
    try:
        for doc in docs:
            update_data = {
                "status": 1,
                "updated_at": firestore.SERVER_TIMESTAMP,
                "marked_by": "meesho_bot",
            }
            if platform:
                # Store platform-specific out-of-stock status in nested map
                update_data["done_platforms"] = ArrayUnion([platform])

            doc.reference.update(update_data)
            print(f"Updated Firebase document for SKU: {sku} (platform={platform})")
    except Exception as e:
        print(f"Error updating Firebase for SKU {sku}: {e}")