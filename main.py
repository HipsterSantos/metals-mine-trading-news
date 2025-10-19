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
    Handles tables with or without currency column.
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
    
    # Determine if currency column is present
    has_currency = False
    header_row = table.find('tr', class_='calendar__header--desktop')
    if header_row:
        ths = header_row.find_all('th')
        for th in ths:
            if th.get('class') and 'calendar__currency' in th.get('class'):
                has_currency = True
                break
    
    # Adjust indices based on currency presence
    time_idx = 1
    sub_idx = 2
    currency_idx = 3 if has_currency else None
    impact_idx = 3 if not has_currency else 4
    event_idx = 4 if not has_currency else 5
    detail_idx = 5 if not has_currency else 6
    actual_idx = 6 if not has_currency else 7
    forecast_idx = 7 if not has_currency else 8
    previous_idx = 8 if not has_currency else 9
    graph_idx = 9 if not has_currency else 10
    
    rows = []
    current_date = None
    
    for tr in table.find('tbody').find_all('tr'):
        if 'calendar__row--day-breaker' in tr.get('class', []):
            current_date = tr.find('td').get_text(strip=True)
            continue
        
        if 'calendar__row' not in tr.get('class', []):
            continue
        
        tds = tr.find_all('td')
        if len(tds) < event_idx + 1:
            continue
        
        row_data = {'Date': current_date or ''}
        
        # Time
        time_div = tds[time_idx].find('div') if len(tds) > time_idx else None
        row_data['Time'] = time_div.get_text(strip=True) if time_div else ''
        
        # Currency (if present)
        if has_currency and len(tds) > currency_idx:
            currency_span = tds[currency_idx].find('span')
            row_data['Currency'] = currency_span.get_text(strip=True) if currency_span else ''
        else:
            row_data['Currency'] = ''
        
        # Impact
        impact_span = tds[impact_idx].find('span', class_=lambda x: x and ('icon--mm-impact' in x or 'icon--ff-impact' in x)) if len(tds) > impact_idx else None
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
        
        # Event
        event_div = tds[event_idx].find('div') if len(tds) > event_idx else None
        event_span = event_div.find('span', class_='calendar__event-title') if event_div else None
        row_data['Event'] = event_span.get_text(strip=True) if event_span else ''
        
        # Actual
        actual_elem = tds[actual_idx].find('span') if len(tds) > actual_idx else None
        if actual_elem:
            row_data['Actual'] = actual_elem.get_text(strip=True)
        else:
            pending_div = tds[actual_idx].find('div', class_='calendar__actual-wait') if len(tds) > actual_idx else None
            row_data['Actual'] = pending_div.get_text(strip=True) if pending_div else ''
        
        # Forecast
        forecast_span = tds[forecast_idx].find('span') if len(tds) > forecast_idx else None
        row_data['Forecast'] = forecast_span.get_text(strip=True) if forecast_span else ''
        
        # Previous
        previous_span = tds[previous_idx].find('span') if len(tds) > previous_idx else None
        row_data['Previous'] = previous_span.get_text(strip=True) if previous_span else ''
        
        # Only add if Event is present
        if row_data['Event']:
            rows.append(row_data)
    
    return pd.DataFrame(rows)

def scrape_economic_calendar_multi(start_date_str, end_date_str=None, days_ahead=1):
    """
    Multi-day scraper. Saves each day to a separate CSV file.
    """
    start_date = datetime.strptime(start_date_str, '%Y-%m-%d')
    if end_date_str:
        end_date = datetime.strptime(end_date_str, '%Y-%m-%d')
    else:
        end_date = start_date + timedelta(days=days_ahead)
    
    for current in pd.date_range(start=start_date, end=end_date):
        month_abbr = current.strftime('%b').lower()
        day_num = current.strftime('%d')
        year = current.strftime('%Y')
        day_str = f"{month_abbr}{day_num}.{year}"
        url = f"https://www.metalsmine.com/calendar?day={day_str}"
        
        try:
            df_day = scrape_economic_calendar(url)
            if not df_day.empty:
                df_day['Full_Date'] = current.strftime('%Y-%m-%d')
                filename = f"economic_calendar_{current.strftime('%Y-%m-%d')}.csv"
                df_day.to_csv(filename, index=False)
                print(f"Successfully scraped and saved {current.strftime('%Y-%m-%d')} to {filename}")
            else:
                print(f"No data for {current.strftime('%Y-%m-%d')}")
        except Exception as e:
            print(f"Error scraping {current.strftime('%Y-%m-%d')}: {e}")
        
        time.sleep(5)  # Delay to avoid detection
    
    print("Scraping complete. Check individual CSV files for each day.")

if __name__ == "__main__":
    start_date = datetime(2025, 10, 14)  # Example: Start from Oct 14, 2025
    end_date = datetime(2025, 10, 18)    # End on Oct 18, 2025 (adjust as needed)
    
    scrape_economic_calendar_multi(start_date.strftime('%Y-%m-%d'), end_date.strftime('%Y-%m-%d'))