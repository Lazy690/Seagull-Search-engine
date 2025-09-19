import re
import time
import json
import sqlite3 as sq
from bs4 import BeautifulSoup

##Load in stopwords##
with open("filter_words.json", "r") as f:
    data = json.load(f)
    stop_words = data["stop_words"]

def pick_webpage_to_index():
    conn = sq.connect("crawler.db")
    c = conn.cursor()

    c.execute("SELECT url, html FROM raw_doc WHERE status = ?", ("unindexed",))
    data = c.fetchone()
    conn.close()
    return data
    
def index_webpage(data):

    current_url = data[0]
    current_html = data[1]

    conn = sq.connect("index.db")
    c = conn.cursor()

    c.execute("""
    CREATE TABLE IF NOT EXISTS doc_info (
            doc_id INTEGER PRIMARY KEY AUTOINCREMENT,
            url TEXT UNIQUE,
            title TEXT,
            length INTEGER
            )
    """)
    c.execute("""
    CREATE TABLE IF NOT EXISTS inverted_index (
            doc_id INTEGER PRIMARY KEY AUTOINCREMENT,
            word TEXT,
            id TEXT,
            tf TEXT
            )
    """)

    soup = BeautifulSoup(current_html, "html.parser")

    ##see if page is english##

    html_tag = soup.find("html")
    try:
        if html_tag.has_attr("lang"):
            if not "en" in html_tag["lang"]:
                print(f"url: {current_url}")
                print("Discarted: not english")
                conn.close()
                conn = sq.connect("crawler.db")
                c = conn.cursor()
                c.execute("DELETE FROM raw_doc WHERE url = ?", (current_url,))
                conn.commit()
                data = c.fetchone()
                
                return
    except AttributeError:
        print("error")
        conn.close()
        conn = sq.connect("crawler.db")
        c = conn.cursor()
        c.execute("DELETE FROM raw_doc WHERE url = ?", (current_url,))
        conn.commit()
        data = c.fetchone()
        return    

    try:
        title = soup.find("title")
        body = soup.find("body")
        p = body.find_all("p")
        a = body.find_all("a")
        text = ""
        for pp in p:
            text += " " + pp.text
        for aa in a:
            text += " " + aa.text
        length = len(text)
        if length < 300:
            print("url too short, not worth it")
            conn.close()
            conn = sq.connect("crawler.db")
            c = conn.cursor()
            c.execute("DELETE FROM raw_doc WHERE url = ?", (current_url,))
            conn.commit()
            data = c.fetchone()
            
            return
        
    except AttributeError:
        print("Error: invalid page!")
        conn.close()
        conn = sq.connect("crawler.db")
        c = conn.cursor()
        c.execute("DELETE FROM raw_doc WHERE url = ?", (current_url,))
        conn.commit()
        data = c.fetchone()
        conn.close()
        return
    
    try:
        c.execute("INSERT INTO doc_info (url, title, length) VALUES (?,?,?)",
                (current_url, title.text, length))
        conn.commit()
    except sq.IntegrityError:
        print("Doc already exists.")
        conn.close()
        
    finally:
        c.execute("SELECT doc_id FROM doc_info WHERE url = ?", (current_url,))
        id_tup = c.fetchone()
        id = id_tup[0]

    ##sanitize the text##

    # Step 1: remove bracketed numbers like [96] or (123)
    text = re.sub(r'[\(\[\{]\d+[\)\]\}]', '', text)
    # Step 2: remove all punctuation except letters/numbers/whitespace
    text = re.sub(r'[^\w\s]', '', text)
    # Step 3: split into tokens
    split_text = text.strip().split()

    filtered_text = [word.lower() for word in split_text 
                    if word.lower() not in stop_words 
                    and not word.isdigit()]

    words_set = set(filtered_text)

    ##count term frequency##
    words_dicts = []
    for word in words_set:
        frequency_count = {}
        frequency_count["word"] = word
        frequency_count["count"] = filtered_text.count(word)
        words_dicts.append(frequency_count)

    for i in words_dicts:
        c.execute("INSERT INTO inverted_index (word, id, tf) VALUES (?,?,?)",
                    (i["word"], id, i["count"]))
    conn.commit()

    conn.close()

    ##update status and delete html on crawler db##
    conn = sq.connect("crawler.db")
    c = conn.cursor()
    c.execute("UPDATE raw_doc SET status = 'indexed' WHERE url = ?", (current_url,))
    conn.commit()
    conn.close()
    
    print("saved sucessfully!")

cycles = 20000
for i in range(1, cycles + 1):

    print("--------")
    print(f"cycle: {i}/{cycles}")
    data = pick_webpage_to_index()
    try:
        if len(data) == 0:
            print("no site available yet.")
            print("waiting...")
            time.sleep(5)
            continue
        else:
            print(f"indexing site: {data[0]}")
            index_webpage(data)
            print("waiting...")
            
            ##CHANGE FOR PRODUCTION!!!##
            time.sleep(5)
    except TypeError:
        continue