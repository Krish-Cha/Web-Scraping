from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import time
import urllib.parse
import sys
import configparser
import psycopg2

config=configparser.ConfigParser()
config.read('config.ini')
db_username = config['DB_Credentials']['username']
db_password = config['DB_Credentials']['password']
db_host = config['DB_Credentials']['host']
db_port = config['DB_Credentials']['port']
db_name = config['DB_Credentials']['db_name']

# ---------------- Config / song ----------------
song = "Broken Angel Arash"   
wait_time = 12              

# ---------------- Chrome setup ----------------
options = webdriver.ChromeOptions()
options.add_argument("--disable-blink-features=AutomationControlled")
options.add_argument("--start-maximized")

driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)

try:
    q = urllib.parse.quote_plus(song)
    search_url = f"https://genius.com/search?q={q}"
    driver.get(search_url)
    print("Opened:", driver.current_url)

    wait = WebDriverWait(driver, wait_time)

    song_link = None
    try:
        elem = wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, "a.mini_card")))
        song_link = elem.get_attribute("href")
        print("Found via a.mini_card:", song_link)
    except Exception:
        try:
            links = wait.until(EC.presence_of_all_elements_located((By.CSS_SELECTOR, "a[href*='/songs/']")))
            for a in links:
                href = a.get_attribute("href")
                if href and "/songs/" in href:
                    song_link = href
                    break
            print("Found songs:", song_link)
        except Exception:
            song_link = None

    if not song_link:
        print("no song found")
        sys.exit(1)

    driver.get(song_link)
    print("Opening song page:", driver.current_url)

    try:
        lyrics_elems = wait.until(EC.presence_of_all_elements_located((By.CSS_SELECTOR, "div[data-lyrics-container='true']")))
        lyrics = "\n".join([el.text for el in lyrics_elems]).strip()
    except Exception:
        lyrics = ""

    if not lyrics:
        try:
            elem = driver.find_element(By.CSS_SELECTOR, ".lyrics")
            lyrics = elem.text.strip()
        except Exception:
            lyrics = ""

    if lyrics:
        print("\n=== LYRICS START ===\n")
        print(lyrics)
        print("\n=== LYRICS END ===\n")
        
        conn=psycopg2.connect(
                host=db_host,
                port=db_port,
                user=db_username,
                password=db_password,
                dbname=db_name
            )
        
        cursor=conn.cursor()
        cursor.execute("DROP TABLE IF EXISTS song_lyrics")
        cursor.execute("""
            CREATE TABLE song_lyrics (
                id SERIAL PRIMARY KEY,
                song_name VARCHAR(255),
                lyrics TEXT
            );
            """)

        print("table created")
        cursor.execute(
                "INSERT INTO song_lyrics (song_name, lyrics) VALUES (%s, %s)",
                (song, lyrics)
            )

        conn.commit()
        cursor.close()
        conn.close()

    time.sleep(4)

except Exception as e:
    print("Error occurred:", e)

finally:
    driver.quit()
