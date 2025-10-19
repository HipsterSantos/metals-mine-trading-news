from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager
from bs4 import BeautifulSoup
import pandas as pd
from datetime import datetime, timedelta
import time

def scrape_economic_calendar(url):
    """
    Scrape using Selenium to bypass anti-bot protection.
    """
    # Set up headless Chrome with anti-detection
    chrome_options = Options()
    chrome_options.add_argument("--headless=new")  # New headless mode
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")
    chrome_options.add_argument("--disable-blink-features=AutomationControlled")
    chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
    chrome_options.add_experimental_option('useAutomationExtension', False)
    chrome_options.add_argument("--user-agent=Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36")
    
    # Add window size for realism
    chrome_options.add_argument("--window-size=1920,1080")
    
    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service, options=chrome_options)
    
    try:
        driver.get(url)
        # Wait for the calendar table to load
        WebDriverWait(driver, 15).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, "table.calendar__table"))
        )
        # Additional wait for dynamic content
        time.sleep(2)
        soup = BeautifulSoup(driver.page_source, 'html.parser')
    finally:
        driver.quit()
    
    # Parse the table
    table = soup.find('table', class_='calendar__table')
    if not table:
        raise ValueError("Calendar table not found on the page.")
    
    rows = []
    current_date = None
    
    for tr in table.find('tbody').find_all('tr'):
        if 'calendar__row--day-breaker' in tr.get('class', []):
            current_date = tr.find('td').get_text(strip=True)
            continue
        
        if 'calendar__row' not in tr.get('class', []):
            continue
        
        tds = tr.find_all('td')
        if len(tds) < 5:
            continue
        
        row_data = {'Date': current_date or ''}
        
        # Time (td[1])
        time_div = tds[1].find('div') if len(tds) > 1 else None
        row_data['Time'] = time_div.get_text(strip=True) if time_div else ''
        
        # Impact (td[3])
        impact_span = tds[3].find('span', class_=lambda x: x and ('icon--mm-impact' in x or 'icon--ff-impact' in x)) if len(tds) > 3 else None
        impact_text = ''
        if impact_span:
            cls = impact_span.get('class', [])
            if any('yel' in c for c in cls):
                impact_text = 'Low'
            elif any('ora' in c for c in cls):
                impact_text = 'Medium'
            elif any('red' in c for c in cls):
                impact_text = 'High'
        row_data['Impact'] = impact_text
        
        # Event (td[4])
        event_div = tds[4].find('div') if len(tds) > 4 else None
        event_span = event_div.find('span', class_='calendar__event-title') if event_div else None
        row_data['Event'] = event_span.get_text(strip=True) if event_span else ''
        
        # Actual (td[6])
        actual_elem = tds[6].find('span') if len(tds) > 6 else None
        if actual_elem:
            row_data['Actual'] = actual_elem.get_text(strip=True)
        else:
            pending_div = tds[6].find('div', class_='calendar__actual-wait') if len(tds) > 6 else None
            row_data['Actual'] = pending_div.get_text(strip=True) if pending_div else ''
        
        # Forecast (td[7])
        forecast_span = tds[7].find('span') if len(tds) > 7 else None
        row_data['Forecast'] = forecast_span.get_text(strip=True) if forecast_span else ''
        
        # Previous (td[8])
        previous_span = tds[8].find('span') if len(tds) > 8 else None
        row_data['Previous'] = previous_span.get_text(strip=True) if previous_span else ''
        
        if row_data['Event']:
            rows.append(row_data)
    
    return pd.DataFrame(rows)

def scrape_economic_calendar_multi(start_date_str, end_date_str=None, days_ahead=1):
    start_date = datetime.strptime(start_date_str, '%Y-%m-%d')
    if end_date_str:
        end_date = datetime.strptime(end_date_str, '%Y-%m-%d')
    else:
        end_date = start_date + timedelta(days=days_ahead)
    
    all_dfs = []
    
    current = start_date
    while current <= end_date:
        month_abbr = current.strftime('%b').lower()
        day_num = current.strftime('%d')
        year = current.strftime('%Y')
        day_str = f"{month_abbr}{day_num}.{year}"
        url = f"https://www.metalsmine.com/calendar?day={day_str}"
        
        try:
            df_day = scrape_economic_calendar(url)
            df_day['Full_Date'] = current.strftime('%Y-%m-%d')
            all_dfs.append(df_day)
            print(f"Successfully scraped {current.strftime('%Y-%m-%d')}")
        except Exception as e:
            print(f"Error scraping {current.strftime('%Y-%m-%d')}: {e}")
        
        time.sleep(5)  # Delay to avoid detection
        
        current += timedelta(days=1)
    
    if all_dfs:
        combined_df = pd.concat(all_dfs, ignore_index=True)
        return combined_df
    return pd.DataFrame()

if __name__ == "__main__":
    start_date = '2025-10-14'
    end_date = '2025-10-16'
    
    df = scrape_economic_calendar_multi(start_date, end_date)
    if not df.empty:
        print(df.to_string(index=False))
        df.to_csv('economic_calendar_multi.csv', index=False)
        print("Data saved to economic_calendar_multi.csv")
    else:
        print("No data scraped. Check errors above.")