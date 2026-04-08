import time
import undetected_chromedriver as uc
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service as ChromeService
from webdriver_manager.chrome import ChromeDriverManager
import pandas as pd
import firebase_admin
from firebase_admin import credentials, firestore

from functions import find_sku, get_catalog_id, get_sku_from_firebase, update_firebase, start_driver, PROFILE_DIR

def main():
    print("getting SKU from firebase...")
    skus = get_sku_from_firebase("meesho")
    if not skus:
        print("No SKUs found in Firebase.")
        return

    driver1 = start_driver()
    driver1.execute_script("document.body.style.zoom='90%'")

    for sku in skus:
        catalog_id = get_catalog_id(sku)
        if not catalog_id or catalog_id == "nan":
            print(f"Catalog ID not found for SKU: {sku}")
            continue

        try:
            driver1.get(f"https://supplier.meesho.com/panel/v3/new/services/yoxpf/inventory/search?query={catalog_id}&type=catalog")
            time.sleep(5)  # Wait for the page to load
            if "login" in driver1.current_url:
                input("Login in browser then press Enter...")
                time.sleep(1)

            #<input placeholder="Search by Catalog ID/Style ID/SKU ID" type="text" class="MuiInputBase-input MuiInputBase-inputAdornedStart css-mnn31" value=""> enter catalog id in search box
            # search_box = driver1.find_element(By.CSS_SELECTOR, "input[placeholder='Search by Catalog ID/Style ID/SKU ID']")
            # search_box.send_keys(catalog_id)

            #<div class="MuiBox-root css-yeouz0"><svg width="16" height="16" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg" color="#3C29B7" class="css-ksoi9d"><path fill-rule="evenodd" clip-rule="evenodd" d="M4.598 20.439l3.671-.735a2 2 0 001.022-.546l8.502-8.502-4-4-8.502 8.502a2 2 0 00-.547 1.022l-.734 3.67a.5.5 0 00.588.589zM15.208 5.24l4 4L20.447 8a2 2 0 000-2.828L19.279 4a2 2 0 00-2.83 0l-1.24 1.241z" fill="#5A5E66"></path></svg></div> click the edit button to allow editing the search box their are multiple edit btns but we want the one that is inside the div with class css-1baulvz and inside that div there is another div with class css-yeouz0 which has the svg icon for edit, we want to click that button
            edit_button = driver1.find_element(By.CSS_SELECTOR, "div.css-1baulvz div.css-yeouz0")
            #click only if the edit button is visible and enabled
            if edit_button.is_displayed() and edit_button.is_enabled():
                edit_button.click() 
                time.sleep(1)
            else:
                print("sku not found")
                continue

            #<input aria-invalid="false" id="820058636-167" type="tel" class="MuiInputBase-input MuiOutlinedInput-input MuiInputBase-inputSizeSmall MuiInputBase-inputAdornedStart MuiInputBase-inputAdornedEnd css-1y3zh1" value="10"> enter 0 in the quantity box
            quantity_box = driver1.find_element(By.CSS_SELECTOR, "input.MuiInputBase-input.MuiOutlinedInput-input.MuiInputBase-inputSizeSmall.MuiInputBase-inputAdornedStart.MuiInputBase-inputAdornedEnd.css-1y3zh1")
            current_value = quantity_box.get_attribute("value")
            if current_value == "0":
                print(f"⏭️ SKU {sku} already has quantity 0, skipping.")
                update_firebase(sku, platform="meesho")
                # driver1.quit()
                continue

            quantity_box.click()
            quantity_box.send_keys("\u0001")  # Ctrl+A to select all
            quantity_box.send_keys("0")

            edit_button = driver1.find_element(By.CSS_SELECTOR, "div.css-1baulvz div.css-yeouz0")
            edit_button.click()  # Click edit button again to save changes
            time.sleep(1)

            update_firebase(sku, platform="meesho")
            time.sleep(2)  # Wait for search results to update

        except Exception as e:
            print(f"An error occurred: {e}")

    driver1.quit()        

if __name__ == "__main__":
    main()