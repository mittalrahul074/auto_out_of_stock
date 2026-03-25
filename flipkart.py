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

from functions import get_sku_from_firebase, update_firebase, start_driver, PROFILE_DIR

def main():
    print("getting SKU from firebase...")
    skus = get_sku_from_firebase("flipkart")
    if not skus:
        print("No SKUs found in Firebase.")
        return

    for sku in skus:
        driver1 = start_driver()
        driver1.execute_script("document.body.style.zoom='90%'")

        try:
            driver1.get(f"https://seller.flipkart.com/index.html#dashboard/listings-management?listingState=ACTIVE&listingsSearchQuery={sku}&partnerContext=ALL")
            time.sleep(5)  # Wait for the page to load
            if "referral_url" in driver1.current_url:
                input("Login in browser then press Enter...")
                time.sleep(1)

            #check if we are in the correct page
            if "listings-management" not in driver1.current_url:
                print(f"Not in listings management page for SKU: {sku}. Current URL: {driver1.current_url}")
                driver1.get(f"https://seller.flipkart.com/index.html#dashboard/listings-management?listingState=ACTIVE&listingsSearchQuery={sku}&partnerContext=ALL")

            #<div><span aria-expanded="false" aria-haspopup="true" class="styles__EditIconWrapper-sc-669up2-0 jGeIBk"><svg xmlns="http://www.w3.org/2000/svg" width="16px" height="16px" viewBox="0 -960 960 960" class="murv-icons" color="#2a55e5" style="fill: currentcolor; stroke: currentcolor;"><title>Edit</title><path d="M180-180h44l472-471-44-44-472 471v44Zm-30 60q-13 0-21.5-8.5T120-150v-73q0-12 5-23.5t13-19.5l557-556q8-8 19-12.5t23-4.5q11 0 22 4.5t20 12.5l44 44q9 9 13 20t4 22q0 11-4.5 22.5T823-694L266-138q-8 8-19.5 13t-23.5 5h-73Zm629-617-41-41 41 41Zm-105 64-22-22 44 44-22-22Z"></path></svg></span></div> click on the edit icon to open the edit btn to open the edit input option but thier are 2 such btn need to click the one inside the class styles__StockWrapper
            edit_btns = driver1.find_elements(By.CSS_SELECTOR, "span.jGeIBk")
            while not edit_btns:
                print(f"No edit buttons found for SKU: {sku}")
                #retry going to the same url after waiting for some time
                time.sleep(5)
                driver1.get(f"https://seller.flipkart.com/index.html#dashboard/listings-management?listingState=ACTIVE&listingsSearchQuery={sku}&partnerContext=ALL")
                time.sleep(5)
                edit_btns = driver1.find_elements(By.CSS_SELECTOR, "span.jGeIBk")

            #continue only if the tboby has only 1 tr
            table_rows = driver1.find_elements(By.CSS_SELECTOR, "tbody tr")
            if len(table_rows) != 1:
                print(f"Expected 1 table row for SKU: {sku}, found {len(table_rows)}")
                driver1.quit()
                continue

            for btn in edit_btns:
                parent = btn.find_element(By.XPATH, "./ancestor::div[contains(@class, 'styles__StockWrapper')]")
                if parent:
                    btn.click()
                    time.sleep(1)
                    break

            #<form><div class="style__ElementWrapper-sc-14dgp1v-0 ijSebP wrapper"><div class="styles__InputContainer-cql555-0 bRTVzV custom-input-container"><input data-testid="test-input" class="styles__StyledInput-cql555-1 jAAnGv custom" placeholder="Enter value" name="value" type="number" id="input-field-stock" value="10"></div><div class="styles__MsgContainer-sc-iw4cy0-10 eVQqdN">The maximum stock quantity you can update is 5000 units per location. For MinOQ listings, the limit is 5000 × MinOQ, per location</div><div class="styles__BannerCtr-sc-iw4cy0-9 fsUsZy"></div><div class="styles__BtnContainer-sc-iw4cy0-8 fmHOVp"><button type="submit" class="styles__StyledButton-sc-5pc2aq-1 bfNzAr secondary " aria-disabled="false"><span class="styles__BtnChild-sc-5pc2aq-2 hHCbNw">Apply</span></button></div></div></form> enter 0 in the input field to make the stock 0 and click on apply button inside this form as their are multiple apply btns but we want the one that is inside the form which has the input field with id input-field-stock and btn has the class styles__StyledButton-sc-5pc2aq-1
            input_field = driver1.find_element(By.CSS_SELECTOR, "input#input-field-stock")
            input_field.clear()
            input_field.send_keys("0")
            time.sleep(1)
            apply_btn = driver1.find_element(By.CSS_SELECTOR, "form div.styles__BtnContainer-sc-iw4cy0-8 button.styles__StyledButton-sc-5pc2aq-1")
            apply_btn.click()

            #<div class="styles__SuccessWrapper-sc-iw4cy0-4 ekOcgY"><i class="fa fa-check"></i><span data-testid="testId-success" class="styles__StateInfo-sc-iw4cy0-2 fXcVnd">Value updated successfully. It will be reflected shortly.</span></div>
            #check if such div or sopan with data-testid="testId-success" is present to confirm that the stock update was successful
            time.sleep(2)
            success_msg = driver1.find_elements(By.CSS_SELECTOR, "div.styles__SuccessWrapper-sc-iw4cy0-4, span[data-testid='testId-success']")
            if success_msg:
                print(f"Stock updated successfully for SKU: {sku}")
                update_firebase(sku, platform="flipkart")

            time.sleep(2)  # Wait for search results to update

        except Exception as e:
            print(f"An error occurred: {e}")

        driver1.quit()

if __name__ == "__main__":
    main()