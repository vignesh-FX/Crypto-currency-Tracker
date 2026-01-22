from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import pandas as pd
import time
import os
import sys

URL = "https://coinmarketcap.com/"
CSV_NAME = "cryptos.csv"
DEBUG_CSV = "cryptos_debug.csv"
PAGE_HTML = "page.html"
PAGE_PNG = "page.png"

def make_driver():
    opts = Options()
    opts.add_argument("--window-size=1400,900")
    # keep browser visible (no headless)
    service = Service(ChromeDriverManager().install())
    return webdriver.Chrome(service=service, options=opts)

def extract_rows(driver):
    wait = WebDriverWait(driver, 20)
    try:
        wait.until(EC.presence_of_element_located((By.XPATH, "//table//tbody//tr")))
    except Exception:
        # continue even if wait times out
        pass
    time.sleep(1)  # allow text to populate

    rows = driver.find_elements(By.XPATH, "//table//tbody//tr")
    data = []
    for row in rows:
        try:
            tds = row.find_elements(By.TAG_NAME, "td")
            if len(tds) < 3:
                continue
            rank = tds[0].text.strip() if len(tds) > 0 else ""
            name_cell = tds[1].text.strip() if len(tds) > 1 else ""
            name_parts = name_cell.split("\n")
            name = name_parts[0].strip() if len(name_parts) > 0 else ""
            symbol = name_parts[1].strip() if len(name_parts) > 1 else ""
            price = tds[2].text.strip() if len(tds) > 2 else ""
            change_24h = tds[3].text.strip() if len(tds) > 3 else ""
            market_cap = tds[6].text.strip() if len(tds) > 6 else ""
            data.append({
                "rank": rank,
                "name": name,
                "symbol": symbol,
                "price": price,
                "24h_change": change_24h,
                "market_cap": market_cap
            })
        except Exception:
            continue
    return data

def save_debug_files(driver):
    try:
        with open(PAGE_HTML, "w", encoding="utf-8") as f:
            f.write(driver.page_source)
    except Exception as e:
        print("Failed to save page.html:", e)
    try:
        driver.save_screenshot(PAGE_PNG)
    except Exception as e:
        print("Failed to save page.png:", e)

def main():
    cwd = os.getcwd()
    print("Working directory:", cwd)
    driver = None
    try:
        driver = make_driver()
        driver.get(URL)
        data = extract_rows(driver)
        # always save page & screenshot for debugging (small cost)
        save_debug_files(driver)

        if not data:
            print("\nScraped rows: 0  (no data extracted)\n")
            # write debug csv explaining failure
            pd.DataFrame([{"debug":"no data scraped; inspect page.html and page.png"}]).to_csv(DEBUG_CSV, index=False)
            print("Wrote debug files:")
            print(" -", os.path.join(cwd, DEBUG_CSV))
            print(" -", os.path.join(cwd, PAGE_HTML))
            print(" -", os.path.join(cwd, PAGE_PNG))
            return

        df = pd.DataFrame(data)
        csv_path = os.path.join(cwd, CSV_NAME)
        df.to_csv(csv_path, index=False)
        print("\nScraped rows:", len(df))
        print("Saved CSV to:", csv_path)
        print("\nFirst rows:\n")
        print(df.head(15).to_string(index=False))
    except Exception as e:
        print("Exception during scrape:", e)
        # try to save debug files if possible
        try:
            if driver:
                save_debug_files(driver)
                print("Saved page.html and page.png for inspection at:", cwd)
        except:
            pass
    finally:
        try:
            if driver:
                driver.quit()
        except:
            pass

if __name__ == "__main__":
    main()