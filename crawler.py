import datetime
import time
import random
import requests
import sqlite3 as sq
import re
from bs4 import BeautifulSoup
from urllib.parse import urlparse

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
    
    
def crawl_cycle(cycle, mode):

    print(f"cycle: {cycle}")
    def deside_next_url(mode):
        #Deside what url to go next and update its status to 'crawling'
        c.execute(f"SELECT url_id, url FROM url_frontier {mode}")
        fetch_from_db = c.fetchone()
        id = fetch_from_db[0]

        c.execute(f"UPDATE url_frontier SET status = ? WHERE url_id = ?", ("crawling", id))
        conn.commit()
        return fetch_from_db 
    inputs =  deside_next_url(mode)
    id = inputs[0]
    new_url = inputs[1]
    print(f"crawling: {new_url}")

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


    html = crawl_reponce.text
    soup = BeautifulSoup(html, "html.parser")
     
    gathered_links = []

    for a_tag in soup.find_all("a"):
        
        try:
            link = a_tag["href"]
            if link[0]  == "#":
               continue
                
            if not re.search("^https://", link):
                 
                base_seed = urlparse(new_url)
                link = f"{base_seed.scheme}://{base_seed.netloc}" + a_tag["href"]
                
            print("-----")
                
            print(link)
            gathered_links.append(link)
                
        except KeyError:
            print("link failed")
        except IndexError:
            print("Index error")
    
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

def cycle_loop(mode):
    cycles = 2500

    for cycle in range(1, cycles+1):
        print("----------")
        crawl_cycle(cycle, mode)   
        time.sleep(random.randint(1, 3))
    print("Done crawling.")
    conn.close()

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
crawl_mode = {
    "wide": "WHERE status = 'pending'", 
    "deep": "WHERE status = 'pending' ORDER BY url_id DESC LIMIT 1",
    "random": "WHERE status = 'pending' ORDER BY RANDOM() LIMIT 1"
}

##user inputs##
print("01. Collect from a seed.")
print("02. Crawl.")

answer = input(">>")

if answer == "1":
    seed = input("What is the seed URL?")
    responce = requests.get(seed, headers=headers)
    get_seed_links(seed)
    input("end")
elif answer == "2":
    mode = input("What mode should it use?")
    cycle_loop(crawl_mode[mode])
    input("end")
else:
    print("error")
    input("end")
