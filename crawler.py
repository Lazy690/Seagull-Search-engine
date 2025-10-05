#!/usr/bin/env python3

import datetime
import time
import random
import requests
import sqlite3 as sq
import functions as fun
import json
from bs4 import BeautifulSoup


with open("filter_words.json", "r")as f:
    data = json.load(f)

    wikipedia_lang_codes_not_en = data["wikipedia_lang_codes_not_en"]
    skip_patterns = data["skip_patterns"]

##create/connect crawler.db and create tables##
conn = sq.connect("crawler.db")
c = conn.cursor()
#url frontier
c.execute("""
CREATE TABLE IF NOT EXISTS url_frontier(
    url_id INTEGER PRIMARY KEY AUTOINCREMENT,
    url TEXT UNIQUE,
    status TEXT,
    discovered_at TEXT,
    layer INTEGER,
    last_crawled TEXT
)
""")
#raw_doc
c.execute("""
CREATE TABLE IF NOT EXISTS raw_doc(
    doc_id INTEGER PRIMARY KEY AUTOINCREMENT,
    url TEXT UNIQUE,
    html TEXT,
    status TEXT,
    fetch_time TEXT
    
)
""")

def get_seed_links(seed):
    
    response = requests.get(seed, headers=headers)

    html = response.text
    soup = BeautifulSoup(html, "html.parser")
    gathered_links = fun.extract_links(seed, 
                                       soup,
                                       wikipedia_lang_codes_not_en,
                                       skip_patterns,
                                        )
    print(gathered_links)
    for link in gathered_links:
        current_time = datetime.datetime.now()
        try:
            c.execute("INSERT INTO url_frontier (url, status, discovered_at, layer, last_crawled) VALUES (?,?,?,?,?)",
                    (link, "pending", seed, 1, current_time))
        except sq.IntegrityError:
            continue
    
    try:
        current_time = datetime.datetime.now()
        c.execute("INSERT INTO raw_doc (url, html, status, fetch_time) VALUES (?,?,?,?)",
                (seed, html, "unindexed", current_time))
    except sq.IntegrityError:
        print(f"url: {seed}")
        print("error: integrety error inserting into raw_doc")
        
    with open("current_layer.txt", "w") as f:
        f.write("1")

    conn.commit()
    
    
def crawl_cycle(cycle, mode, l):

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
    id, new_url = inputs 
    print(f"crawling: {new_url}")

    try: 
        crawl_response = requests.get(new_url, headers=headers)
        if "text/html" not in crawl_response.headers.get("Content-Type", ""):
            print("no html detected")
            return
    except requests.exceptions.MissingSchema:
        c.execute(f"UPDATE url_frontier SET status = ? WHERE url_id = ?", ("error", id))
        conn.commit()
        print(f"error: requests.exceptions.MissingSchema")
        return
    except requests.exceptions.InvalidSchema:
        c.execute(f"UPDATE url_frontier SET status = ? WHERE url_id = ?", ("error", id))
        conn.commit()
        print(f"error: requests.exceptions.InvalidSchema")
        return
    except requests.exceptions.SSLError:
        c.execute(f"UPDATE url_frontier SET status = ? WHERE url_id = ?", ("error", id))
        conn.commit()
        print(f"error: requests.exceptions.SSLError")
        return
    except:
        c.execute(f"UPDATE url_frontier SET status = ? WHERE url_id = ?", ("error", id))
        conn.commit()
        print(f"error: unknown")
        return

    if not crawl_response.status_code == 200:
        print(f"Error")
        c.execute(f"UPDATE url_frontier SET status = ? WHERE url_id = ?", 
                  ("error", id))
        conn.commit()
        return


    html = crawl_response.text
    soup = BeautifulSoup(html, "html.parser")

    gathered_links = fun.extract_links(new_url, 
                                       soup,
                                       wikipedia_lang_codes_not_en,
                                       skip_patterns
                                      )
    
    for link in gathered_links:
        
        current_time = datetime.datetime.now()
        try:
            c.execute(f"INSERT INTO url_frontier (url, status, discovered_at, layer, last_crawled) VALUES (?,?,?,?,?)",
                    (link, "pending", new_url, l + 1, current_time))
            

        except sq.IntegrityError:
            continue
    
    try:
        current_time = datetime.datetime.now()
        c.execute("INSERT INTO raw_doc (url, html, status, fetch_time) VALUES (?,?,?,?)",
                (new_url, html, "unindexed", current_time))
        
    except sq.IntegrityError:
        print("error")
    
    c.execute(f"UPDATE url_frontier SET status = ? WHERE url_id = ?", ("done", id))
    conn.commit()

    print("Sucess!")

def cycle_loop(mode):
    
    with open("config.json", "r") as f:
        c = json.load(f)

    cycle = c["cycles"]

    while True:
        layer = determine_layer()
        l = layer
        if l == 3:
            #reset the layer counter
            print("Resetting layer counter...")
            with open("current_layer.txt", "w") as f:
                f.write("1")
            continue
        print("----------")
        crawl_cycle(cycle, mode, l)
        cycle -= 1
        c["cycles"] = cycle
        with open("config.json", "w") as f:
            json.dump(c, f, indent=4)
        time.sleep(random.randint(1,4))

    print("Done crawling.")
    conn.close()

def load_seeds(seeds):
    seeds_dict ={seed: "uncrawled" for seed in seeds}
    with open("seeds.json", "w") as f:
        json.dump(seeds_dict, f, indent=4)

    
    

def determine_layer():
    with open("current_layer.txt", "r") as f:
        layer = int(f.read())

    c.execute(f"""SELECT CASE 
                    WHEN COUNT(DISTINCT status) = 1 AND MIN(status) = 'done'
                    THEN 1
                    ELSE 0
                END AS all_done
              FROM url_frontier
              WHERE status != 'error' AND status != 'crawling' AND layer = {layer}
    """)
    result = c.fetchone()[0]
    if result == 1:
        print("adding a layer")
        layer += 1
        time.sleep(5)
        with open("current_layer.txt", "w") as f:
           f.write(str(layer))
        
    return layer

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


seeds_queue = []

##user inputs##
print("01. Collect from a seed.")
print("02. Crawl.")

answer = input(">> ")

if answer == "1":
    while True:
        print("Insert seed URLs: ")
        print("write q if finished")
        seed = input(">> ")
        if seed.lower() == "q":
            break
        else:
            seeds_queue.append(seed)
    
    for seed in seeds_queue:
        get_seed_links(seed)
    input("end")
elif answer == "2":
    mode = input("What mode should it use?")
    cycle_loop(crawl_mode[mode])
    input("end")
else:
    print("error")
    input("end")

