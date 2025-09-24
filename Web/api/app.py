from flask import Flask, request, jsonify
import search_function as sh
from flask_cors import CORS

app = Flask(__name__)

CORS(app, resources={r"/search": {"origins": "http://127.0.0.1:5500"}})

@app.route("/")
def home():
    return "This is the api for the search engine SEAgull"

@app.route("/search", methods=["POST"])
def search():

    data = request.get_json()
    text = data["text"]
    limit = data["limit"]

    if text == "":
        return False
    results = sh.search(text, limit)
    return jsonify(results)

if __name__ == "__main__":
    app.run(port=5000, debug=True)