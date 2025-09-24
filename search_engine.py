import sqlite3 as sq
import re
import math
import json
import requests

##Load in stopwords##
def open_stop_words():
    with open("filter_words.json", "r") as f:
        data = json.load(f)
        return data["stop_words"]

stop_words = open_stop_words()
conn = sq.connect("index.db")
c = conn.cursor()

def search(text, c, stop_words):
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

    words = set(filtered_text)
    total_docs = c.execute("SELECT COUNT(*) FROM doc_info").fetchone()[0]

    doc_scores = {}

    for word in words:
        # get docs containing this word
        results = c.execute("SELECT id, tf FROM inverted_index WHERE word = ?", (word,)).fetchall()
        if not results:
            continue

        # how many docs have this word (for IDF)
        docs_with_word = len(results)
        idf = math.log(total_docs / docs_with_word)

        for doc_id, freq in results:
            tf = int(freq)
            score = tf * idf
            doc_scores[doc_id] = doc_scores.get(doc_id, 0) + score

    # sort by score, highest first
    ranked = sorted(doc_scores.items(), key=lambda x: x[1], reverse=True)
    return ranked
def interface():
    while True:
        try:
            print("--SEA search engine---")
            print("\n")
            query = input("search >> ")

            text = str(query)
            break
        except TypeError:
            print("input error")
            continue

    results = requests.post("http://127.0.0.1:5000/search", json={"text": query, "limit": 10})

    results_pack = results.json()

    for i in results_pack:
        print("--------")
        print(i["title"])
        print(i["doc_id"], i["url"], i["score"])
interface()
conn.close()
