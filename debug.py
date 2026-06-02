from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from webdriver_manager.chrome import ChromeDriverManager
import time

options = Options()
options.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")
# NO headless this time - opens real visible browser

driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)

driver.get("https://www.justdial.com/Chennai/restaurants")
time.sleep(5)

# Save the page HTML so we can inspect it
with open("page.html", "w", encoding="utf-8") as f:
    f.write(driver.page_source)

print("Page title:", driver.title)
print("Page saved to page.html")

input("Press Enter to close browser...")
driver.quit()