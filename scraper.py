import requests
from bs4 import BeautifulSoup
import os

def get_proxy_config():
    """Configures proxy settings from environment variables."""
    user = os.environ.get("BRD_USERNAME")
    password = os.environ.get("BRD_PASSWORD")
    if not user or not password:
        return None
    
    proxy_url = f"http://{user}:{password}@142.111.48.253:7030"
    return {"http": proxy_url, "https": proxy_url}

def scrape_ebay(query: str):
    """
    Scrapes eBay for a given search query, handling proxy and fallbacks.
    """
    url = f"https://www.ebay.com/sch/i.html?_nkw={query.replace(' ', '+')}&_sop=12"
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept-Language": "en-US,en;q=0.9",
        "Referer": "https://www.google.com/"
    }
    
    proxies = get_proxy_config()
    response = None

    # Attempt with proxy first
    if proxies:
        try:
            print("--- Scraping: Attempting request with proxy... ---")
            response = requests.get(url, headers=headers, proxies=proxies, timeout=20)
            if response.status_code != 200:
                print(f"--- Scraping: Proxy returned status {response.status_code}. Retrying without proxy. ---")
                response = None
        except Exception as e:
            print(f"--- Scraping: Proxy request failed ({e}). Retrying without proxy. ---")
            response = None
            
    # Fallback to direct connection
    if response is None:
        try:
            print("--- Scraping: Attempting request without proxy... ---")
            response = requests.get(url, headers=headers, timeout=20)
        except Exception as e:
            print(f"--- Scraping: Direct request failed: {e} ---")
            return []

    if not response or response.status_code != 200:
        print(f"--- Scraping: Failed to retrieve data. Status code: {response.status_code if response else 'N/A'} ---")
        return []

    # Parse the HTML
    soup = BeautifulSoup(response.text, 'html.parser')
    items = soup.select('.s-item__info, .s-card, .s-item__wrapper')
    product_list = []

    for item in items:
        title_elem = item.select_one('.s-item__title, .s-card__title, [role="heading"]')
        price_elem = item.select_one('.s-item__price, .s-card__price')

        if title_elem and price_elem:
            name = title_elem.get_text(strip=True).replace("New Listing", "").replace("Opens in a new window or tab", "").strip()
            price = price_elem.get_text(strip=True)

            if not name or "Shop on eBay" in name:
                continue

            product_list.append({"Product Name": name, "Price": price})

    # Clean up the first item if it's a header
    if product_list and "results for" in product_list[0]["Product Name"].lower():
        product_list.pop(0)
        
    print(f"--- Scraping: Found {len(product_list)} items. ---")
    return product_list
