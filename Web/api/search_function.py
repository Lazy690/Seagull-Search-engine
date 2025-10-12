import sqlite3 as sq
import re
import math
import json
import os

def search(text, limit=10):
        
        BASE_DIR = os.path.dirname(os.path.abspath(__file__))

        ##Load in stopwords##
        def open_stop_words():
            stop_path = os.path.join(BASE_DIR, "stop_words.json")
            with open(stop_path, "r") as f:
                data = json.load(f)
                return data["stop_words"]

        stop_words = open_stop_words()
        conn = sq.connect("index.db")
        c = conn.cursor()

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

                # 🔹 Added: Title weighting
                title = c.execute("SELECT title FROM doc_info WHERE doc_id = ?", (doc_id,)).fetchone()[0].lower()
                if word in title:
                    score *= 2.5  # give extra weight if word appears in title

                doc_scores[doc_id] = doc_scores.get(doc_id, 0) + score

        # sort by score, highest first
        ranked = sorted(doc_scores.items(), key=lambda x: x[1], reverse=True)

        results = []
        for doc_id, score in ranked[::limit]:
            url = c.execute("SELECT url, title FROM doc_info WHERE doc_id = ?", (doc_id,)).fetchone()
            results_dict = {}
            results_dict["doc_id"] = doc_id
            results_dict["title"] = url[1]
            results_dict["url"] = url[0]
            results_dict["score"] = round(score, 2)

            results.append(results_dict)

        return results
