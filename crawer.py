import datetime
import time
import random
import requests
import sqlite3 as sq
import re
from bs4 import BeautifulSoup
from urllib.parse import urlparse

seed = "https://en.wikipedia.org/wiki/Computer_science"
headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                  "AppleWebKit/537.36 (KHTML, like Gecko) "
                  "Chrome/122.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,"
              "image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7",
    "Accept-Language": "en-US,en;q=0.9",
    "Accept-Encoding": "gzip, deflate, br",
    "Connection": "keep-alive",
    "Upgrade-Insecure-Requests": "1",
    "Sec-Fetch-Dest": "document",
    "Sec-Fetch-Mode": "navigate",
    "Sec-Fetch-Site": "none",
    "Sec-Fetch-User": "?1",
    "Cache-Control": "max-age=0",
}


responce = requests.get(seed, headers=headers)
page_limit = 10
page = 0

conn = sq.connect("crawler.db")
c = conn.cursor()
c.execute("PRAGMA foreign_keys = ON;")

c.execute("""
CREATE TABLE IF NOT EXISTS url_frontier(
    url_id INTEGER PRIMARY KEY AUTOINCREMENT,
    url TEXT UNIQUE,
    status TEXT,
    discovered_at TEXT,
    last_crawled TEXT
)
""")

c.execute("""
CREATE TABLE IF NOT EXISTS raw_doc(
    doc_id INTEGER PRIMARY KEY AUTOINCREMENT,
    url TEXT,
    html TEXT,
    fetch_time TEXT
    
)
""")

def get_seed_links(seed):

    html = responce.text
    soup = BeautifulSoup(html, "html.parser")
     

    gathered_links = []
   
    for a_tag in soup.find_all("a"):
        
        try:
            link = a_tag["href"]
            if link[0]  == "#":
               continue
                
            if not re.search("^https://", link):
                 
                base_seed = urlparse(seed)
                link = f"{base_seed.scheme}://{base_seed.netloc}" + a_tag["href"]
                
            print("-----")
                
            print(link)
            gathered_links.append(link)
                
        except KeyError:
            print("link failed")

    for link in gathered_links:
        current_time = datetime.datetime.now()
        try:
            c.execute("INSERT INTO url_frontier (url, status, discovered_at, last_crawled) VALUES (?,?,?,?)",
                    (link, "pending", seed, current_time))
        except sq.IntegrityError:
            continue

    try:
        current_time = datetime.datetime.now()
        c.execute("INSERT INTO raw_doc (url, html, fetch_time) VALUES (?,?,?)",
                (seed, html, current_time))
    except sq.IntegrityError:
        print("error")

    conn.commit()
    
def crawl_cycle(cycle):

    print(f"cycle: {cycle}")

    #Deside what url to go next and update its status to 'crawling'
    c.execute("SELECT url_id, url FROM url_frontier WHERE status = 'pending'")
    fetch_from_db = c.fetchone()
    id = fetch_from_db[0]

    new_url = fetch_from_db[1]

    print(f"crawling: {new_url}")

    c.execute(f"UPDATE url_frontier SET status = ? WHERE url_id = ?", ("crawling", id))
    conn.commit()




    try: 
        crawl_reponce = requests.get(new_url, headers=headers)
    except requests.exceptions.MissingSchema:
        c.execute("UPDATE url_frontier SET status = ? WHERE url_id = ?", ("error", id))
        conn.commit()
        print(f"error: requests.exceptions.MissingSchema")
        return
    except requests.exceptions.InvalidSchema:
        c.execute("UPDATE url_frontier SET status = ? WHERE url_id = ?", ("error", id))
        conn.commit()
        print(f"error: requests.exceptions.InvalidSchema")
        return

    if not crawl_reponce.status_code == 200:
        print(f"Error: {crawl_reponce.status_code}")
        c.execute("UPDATE url_frontier SET status = ? WHERE url_id = ?", 
                  (f"error: {crawl_reponce.status_code}", id))
        conn.commit()
        return


    html = responce.text
    soup = BeautifulSoup(html, "html.parser")
     
    gathered_links = []

    for a_tag in soup.find_all("a"):
        
        try:
            link = a_tag["href"]
            if link[0]  == "#":
               continue
                
            if not re.search("^https://", link):
                 
                base_seed = urlparse(seed)
                link = f"{base_seed.scheme}://{base_seed.netloc}" + a_tag["href"]
                
            print("-----")
                
            print(link)
            gathered_links.append(link)
                
        except KeyError:
            print("link failed")
    
    for link in gathered_links:
        current_time = datetime.datetime.now()
        try:
            c.execute("INSERT INTO url_frontier (url, status, discovered_at, last_crawled) VALUES (?,?,?,?)",
                    (link, "pending", new_url, current_time))
        except sq.IntegrityError:
            continue
    
    try:
        current_time = datetime.datetime.now()
        c.execute("INSERT INTO raw_doc (url, html, fetch_time) VALUES (?,?,?)",
                (new_url, html, current_time))
    except sq.IntegrityError:
        print("error")
    
    c.execute("UPDATE url_frontier SET status = ? WHERE url_id = ?", ("done", id))
    conn.commit()

    print("Sucess!")
    
    
get_seed_links(seed)

cycles = 30

for cycle in range(1, cycles+1):
    print("----------")
    crawl_cycle(cycle)   
    time.sleep(random.randint(1, 3))
print("Done crawling.")
conn.close()


    
   

