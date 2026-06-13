from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.common.action_chains import ActionChains
from webdriver_manager.chrome import ChromeDriverManager
from dotenv import load_dotenv
import psycopg2
import os
import time
import re

load_dotenv()

def get_db():
    return psycopg2.connect(os.getenv("DATABASE_URL"))

def get_driver():
    options = Options()
    options.add_argument("--headless")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    options.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")
    driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)
    return driver

def scroll_and_collect(driver, max_scrolls=10):
    """Scroll the results panel to load more businesses"""
    results_panel = driver.find_element(By.CSS_SELECTOR, "div[role='feed']")
    last_count = 0

    for _ in range(max_scrolls):
        driver.execute_script("arguments[0].scrollTop = arguments[0].scrollHeight", results_panel)
        time.sleep(2)
        cards = driver.find_elements(By.CSS_SELECTOR, "div.Nv2PK")
        if len(cards) == last_count:
            break
        last_count = len(cards)

    return driver.find_elements(By.CSS_SELECTOR, "div.Nv2PK")

def parse_card(card, city, category):
    try:
        text_lines = card.text.strip().split("\n")
        text_lines = [l.strip() for l in text_lines if l.strip()]

        name = text_lines[0] if len(text_lines) > 0 else None

        rating = None
        for line in text_lines:
            try:
                val = float(line)
                if 1.0 <= val <= 5.0:
                    rating = val
                    break
            except:
                pass

        address = None
        for line in text_lines:
            if any(char.isdigit() for char in line) and len(line) > 10:
                if "Open" not in line and "Closes" not in line:
                    address = line
                    break

        pin_match = re.search(r'\b\d{6}\b', address) if address else None
        pincode = pin_match.group() if pin_match else None

        # clean up address — remove category prefix like "Restaurant · "
        if address and "·" in address:
            parts = address.split("·")
            address = parts[-1].strip()

        return {
            "name": name,
            "rating": rating,
            "address": address,
            "pincode": pincode,
            "phone": None,
            "city": city,
            "category": category,
            "source": "google_maps"
        }
    except Exception as e:
        return None

def scrape_google_maps(driver, city, category):
    url = f"https://www.google.com/maps/search/{category}+in+{city}"
    businesses = []

    try:
        driver.get(url)
        time.sleep(4)

        cards = scroll_and_collect(driver, max_scrolls=10)
        print(f"  Found {len(cards)} cards")

        for card in cards:
            parsed = parse_card(card, city, category)
            if parsed and parsed["name"]:
                businesses.append(parsed)

        print(f"✅ {city} - {category}: {len(businesses)} records")

    except Exception as e:
        print(f"❌ Failed {city} - {category}: {e}")

    return businesses

def save_to_db(businesses, retries=3):
    if not businesses:
        return
    for attempt in range(retries):
        try:
            conn = get_db()
            cur = conn.cursor()
            saved = 0
            skipped = 0
            for b in businesses:
                try:
                    cur.execute("""
                        INSERT INTO businesses (name, category, city, pincode, phone, address, rating, source)
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                        ON CONFLICT (name, city, category) DO NOTHING
                    """, (b["name"], b["category"], b["city"], b["pincode"],
                          b["phone"], b["address"], b["rating"], b["source"]))
                    if cur.rowcount > 0:
                        saved += 1
                    else:
                        skipped += 1
                except Exception as e:
                    print(f"Row error: {e}")
            conn.commit()
            cur.close()
            conn.close()
            print(f"💾 Saved {saved} new, skipped {skipped} duplicates")
            return
        except Exception as e:
            print(f"⚠️ DB connection failed (attempt {attempt+1}/{retries}): {e}")
            time.sleep(5)
    print("❌ Failed to save after 3 attempts, skipping batch")
cities = [
    # # Original 15
    # "Chennai", "Mumbai", "Delhi", "Bangalore", "Hyderabad",
    # "Pune", "Kolkata", "Ahmedabad", "Jaipur", "Surat",
    # "Lucknow", "Kochi", "Coimbatore", "Madurai", "Chandigarh",

    # # Metro & Tier 1
    # "Nagpur", "Indore", "Bhopal", 
    # "Patna", "Vadodara",
    # "Agra", "Nashik", "Faridabad", "Meerut", "Rajkot",

    # # Tier 2 South
    # "Visakhapatnam", "Vijayawada", "Mysuru", "Mangalore",
    # "Thiruvananthapuram", "Kozhikode", "Tiruchirappalli",
    # "Salem", "Tirunelveli", "Vellore",

    # # Tier 2 North
    # "Varanasi", "Allahabad", "Kanpur", "Ghaziabad", "Noida",
    # "Amritsar", "Ludhiana", 
    "Jodhpur", "Udaipur", "Ajmer",

    # Tier 2 East
    "Bhubaneswar", "Cuttack", "Guwahati", "Ranchi",
    "Jamshedpur", "Dhanbad",

    # Tier 2 West
    "Aurangabad", "Solapur", "Kolhapur", "Thane",
    "Navi Mumbai", "Srinagar"
]
categories = [
    "restaurants", "hospitals", "hotels", "electricians", "plumbers",
    "gyms", "salons", "pharmacies", "schools", "dentists",
    "lawyers", "architects", "caterers", "florists", "jewellers"
]

if __name__ == "__main__":
    print("🚀 Starting scraper...")
    driver = get_driver()
    total = 0

    try:
        for city in cities:
            for category in categories:
                data = scrape_google_maps(driver, city, category)
                save_to_db(data)
                total += len(data)
                time.sleep(2)
    finally:
        driver.quit()

    print(f"\n✅ Done! Total records scraped: {total}")