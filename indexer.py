#!/usr/bin/env python3

import re
import time
import json
import sqlite3 as sq
from bs4 import BeautifulSoup

## Load stopwords ##
with open("filter_words.json", "r") as f:
    data = json.load(f)
    stop_words = data["stop_words"]

# --- Helper functions ---

def pick_webpage_to_index():
    with sq.connect("crawler.db") as conn:
        c = conn.cursor()
        c.execute("SELECT url, html FROM raw_doc WHERE status = ?", ("unindexed",))
        data = c.fetchone()
    return data

def delete_from_crawler(url):
    with sq.connect("crawler.db") as conn:
        c = conn.cursor()
        c.execute("DELETE FROM raw_doc WHERE url = ?", (url,))
        conn.commit()

def mark_as_indexed(url):
    with sq.connect("crawler.db") as conn:
        c = conn.cursor()
        c.execute("UPDATE raw_doc SET status = 'indexed' WHERE url = ?", (url,))
        conn.commit()

# --- Main indexing function ---

def index_webpage(data):
    current_url, current_html = data

    soup = BeautifulSoup(current_html, "html.parser")

    # Check if page language is English or Portuguese
    html_tag = soup.find("html")
    if html_tag and html_tag.has_attr("lang"):
        lang = html_tag["lang"].lower()
        if not ("en" in lang or "pt" in lang):
            print(f"url: {current_url}")
            print("Discarded: not English or Portuguese")
            delete_from_crawler(current_url)
            return

    # Try extracting title, body, and text
    try:
        title = soup.find("title")
        body = soup.find("body")
        if not body:
            raise AttributeError

        text = ""
        for tag in body.find_all(["p", "a"]):
            text += " " + tag.get_text()

        length = len(text)
        if length < 300:
            print("url too short, not worth it")
            delete_from_crawler(current_url)
            return

    except AttributeError:
        print("Error: invalid page!")
        delete_from_crawler(current_url)
        return

    # Insert into index.db
    with sq.connect("index.db") as conn:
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
            word TEXT,
            id INTEGER,
            tf INTEGER
        )
        """)

        try:
            c.execute("INSERT INTO doc_info (url, title, length) VALUES (?, ?, ?)",
                      (current_url, title.text if title else "", length))
            conn.commit()
        except sq.IntegrityError:
            print("Doc already exists.")
            return

        # Get the doc_id
        c.execute("SELECT doc_id FROM doc_info WHERE url = ?", (current_url,))
        id_row = c.fetchone()
        if not id_row:
            print("Error: could not retrieve doc_id.")
            return
        doc_id = id_row[0]

        # --- Process text ---
        text = re.sub(r'[\(\[\{]\d+[\)\]\}]', '', text)
        text = re.sub(r'[^\w\s]', '', text)
        tokens = text.strip().split()

        filtered = [w.lower() for w in tokens if w.lower() not in stop_words and not w.isdigit()]
        words_set = set(filtered)

        # Count term frequency
        for word in words_set:
            tf = filtered.count(word)
            c.execute("INSERT INTO inverted_index (word, id, tf) VALUES (?, ?, ?)",
                      (word, doc_id, tf))
        conn.commit()

    # Mark as indexed in crawler.db
    mark_as_indexed(current_url)
    print("Saved successfully!")

# --- Main loop ---

cycles = 20000000
for i in range(1, cycles + 1):
    print("--------")
    print(f"cycle: {i}/{cycles}")
    data = pick_webpage_to_index()

    if not data:
        print("No site available yet.")
        print("Waiting...")
        time.sleep(5)
        continue

    print(f"Indexing site: {data[0]}")
    try:
        index_webpage(data)
    except Exception as e:
        print(f"Error while indexing {data[0]}: {e}")
        continue
