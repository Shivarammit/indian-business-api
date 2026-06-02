from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from webdriver_manager.chrome import ChromeDriverManager
import time

options = Options()
options.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")
# visible browser first to see whats happening

driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)

driver.get("https://www.google.com/maps/search/restaurants+in+Chennai")
time.sleep(5)

cards = driver.find_elements(By.CSS_SELECTOR, "div.Nv2PK")
print(f"Found {len(cards)} business cards")

for card in cards[:3]:
    print(card.text)
    print("---")

input("Press Enter to close...")
driver.quit()