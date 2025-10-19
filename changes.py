


import requests
from bs4 import BeautifulSoup
import pandas as pd 
from datetime import datetime

def scrape_economic_calendar(url):
    """
    Scrape the economic calendar from metalsmine , myforexfactory,engergy and so on.

    Args: 
        url (str): The URL of the economic calendar page.
    Returns:
    pd.DateFrame: A DataFrame containing the scraped economic calendar data.

    """
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/58.0.3029.110 Safari/537.3"
    }
    
    response = requests.get(url,headers=headers)
    response.raise_for_status()
    
    soup = BeautifulSoup(response.content, 'html.parser')

    table = soup.find('table',class_='calendar__table')
    if not table: 
        raise ValueError("Could not find the economic calendar table on the page. ")
    
    headers_row = table.find('tr',class_='calendar__header--desktop')
    if headers_row:
        headers = [ th.get_text(strip=True) for th in headers_row.find_all('th')]
    else:
        headers = ['Date','Time','Impact','Event','Actual','Forecast','Previous']

    rows = []
    current_date = None

    for tr in table.find('tbody').find_all('tr',class_='calendar__row'):
        
