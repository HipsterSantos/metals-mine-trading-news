# app.py
# pip install selenium webdriver-manager pandas
# (also recommended: pip install selenium-stealth)

import time
import pandas as pd
from datetime import datetime
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from webdriver_manager.chrome import ChromeDriverManager
from selenium_stealth import stealth   # optional but strongly recommended

def scrape_metals_prices_with_selenium():
    options = Options()
    options.add_argument("--headless=new")           # new headless mode (less detectable)
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_argument("--window-size=1920,1080")
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    options.add_experimental_option('useAutomationExtension', False)

    driver = webdriver.Chrome(
        service=Service(ChromeDriverManager().install()),
        options=options
    )

    # Apply stealth (very helpful against fingerprinting)
    stealth(driver,
            languages=["en-US", "en"],
            vendor="Google Inc.",
            platform="Win32",
            webgl_vendor="Intel Inc.",
            renderer="Intel Iris OpenGL Engine",
            fix_hairline=True,
            run_on_insecure_origins=False
    )

    url = "https://www.metalsmine.com/"
    try:
        driver.get(url)
        time.sleep(4.5)  # give time for JS to load prices

        # You can try different selectors — inspect the page
        # Common patterns 2025–2026:
        # table with class containing "live-prices", "metrics", "instrument"
        # or divs with data-symbol="XAUUSD", "XAGUSD" etc.

        data = []
        # Example selector — adjust after you inspect the real page
        rows = driver.find_elements(By.CSS_SELECTOR, "table tr, div.price-row, div.instrument")

        for row in rows:
            try:
                cells = row.find_elements(By.TAG_NAME, "td")
                if len(cells) < 3:
                    continue

                metal = cells[0].text.strip()
                price = cells[1].text.strip()
                change = cells[2].text.strip() if len(cells) > 2 else ""
                pct   = cells[3].text.strip() if len(cells) > 3 else ""

                if metal and price and "gold" in metal.lower() or "silver" in metal.lower():
                    data.append({
                        "Metal": metal,
                        "Price": price,
                        "Change": change,
                        "% Change": pct,
                        "Scraped": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    })
            except:
                continue

        driver.quit()

        if data:
            df = pd.DataFrame(data)
            print(df.to_string(index=False))
            return df
        else:
            print("No price rows found — selector probably wrong")
            return None

    except Exception as e:
        print(f"Selenium error: {e}")
        driver.quit()
        return None


if __name__ == "__main__":
    print("Trying to scrape MetalsMine with Selenium headless...\n")
    scrape_metals_prices_with_selenium()