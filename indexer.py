import re
import sqlite3 as sq
from bs4 import BeautifulSoup
 
##Load in stopwords##
with open("stop_words.txt", "r") as f:
    file = f.read()
    stop_words = file.split()
    

conn = sq.connect("crawler.db")
c = conn.cursor()

c.execute("SELECT url, html FROM raw_doc")
data = c.fetchone()
current_url = data[0]
current_html = data[1]
conn.close()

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

title = soup.find("title")
body = soup.find("body")
p = body.find_all("p")
text = ""
for pp in p:
    text += " " + pp.text
length = len(text)
try:
    c.execute("INSERT INTO doc_info (url, title, length) VALUES (?,?,?)",
            (current_url, title.text, length))
    conn.commit()
except sq.IntegrityError:
    print("Doc already exists.")
finally:
    c.execute("SELECT doc_id FROM doc_info WHERE url = ?", (current_url,))
    id_tup = c.fetchone()
    id = id_tup[0]

##sanitize the text##

no_punctuation = re.sub(r'[^\w\s]', '', text)
split_text = no_punctuation.strip().split()

filtered_text = [word.lower() for word in split_text if not word.lower() in stop_words]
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
