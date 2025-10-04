from flask import Flask, request, jsonify
import search_function as sh
from flask_cors import CORS
import os

app = Flask(__name__)
CORS(app, origins=["https://seagullsearch.netlify.app", "http://127.0.0.1:5500"])


@app.route("/")
def home():
    return "This is the API for the search engine SEAgull"

@app.route("/search", methods=["POST"])
def search():
    data = request.get_json()
    text = data.get("text", "")
    limit = data.get("limit", 10)

    if text == "":
        return jsonify([])

    results = sh.search(text, limit)
    return jsonify(results)

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
    #:)
