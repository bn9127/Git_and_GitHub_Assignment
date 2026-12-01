import json
import os
from dotenv import load_dotenv
from flask import Flask, jsonify, redirect, render_template, request, url_for
from pymongo import MongoClient
from pymongo.errors import PyMongoError

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "devops-git-github-secret-key")

MONGO_URI = os.getenv("MONGO_URI", "")
DB_NAME = os.getenv("DB_NAME", "devops_assignment")
COLLECTION_NAME = os.getenv("COLLECTION_NAME", "submissions")
TODO_COLLECTION_NAME = os.getenv("TODO_COLLECTION_NAME", "todo_items")
DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data.json")


def get_collections():
    if not MONGO_URI or "<username>" in MONGO_URI or "<password>" in MONGO_URI:
        raise ValueError("MONGO_URI is not configured in .env.")
    client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000)
    db = client[DB_NAME]
    return db[COLLECTION_NAME], db[TODO_COLLECTION_NAME]


@app.route("/api", methods=["GET"])
def get_api_data():
    try:
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, list):
            return jsonify({"error": "Backend JSON file must contain a JSON list."}), 500
        return jsonify(data), 200
    except FileNotFoundError:
        return jsonify({"error": "data.json file not found on server."}), 404
    except json.JSONDecodeError as exc:
        return jsonify({"error": f"Invalid JSON format: {str(exc)}"}), 500


@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip()
        role = request.form.get("role", "").strip()

        if not name or not email:
            return render_template(
                "index.html",
                error="Name and Email are required fields.",
                form_data={"name": name, "email": email, "role": role},
            )

        try:
            submissions_col, _ = get_collections()
            submissions_col.insert_one({"name": name, "email": email, "role": role})
            return redirect(url_for("success"))
        except (ValueError, PyMongoError) as exc:
            return render_template(
                "index.html",
                error=f"Database Error: {str(exc)}",
                form_data={"name": name, "email": email, "role": role},
            )

    return render_template("index.html", error=None, form_data={})


@app.route("/todo", methods=["GET"])
def todo_page():
    return render_template("todo.html", error=None, form_data={})


@app.route("/submittodoitem", methods=["POST"])
def submit_todo_item():
    item_id = request.form.get("itemId", "").strip()
    item_uuid = request.form.get("itemUuid", "").strip()
    item_hash = request.form.get("itemHash", "").strip()
    item_name = request.form.get("itemName", "").strip()
    item_description = request.form.get("itemDescription", "").strip()

    if not item_name or not item_description:
        return (
            jsonify({"error": "Both itemName and itemDescription are required."}),
            400,
        )

    todo_document = {
        "itemId": item_id,
        "itemUuid": item_uuid,
        "itemHash": item_hash,
        "itemName": item_name,
        "itemDescription": item_description,
    }

    try:
        _, todo_col = get_collections()
        result = todo_col.insert_one(todo_document)
        return (
            jsonify(
                {
                    "message": "To-Do item stored successfully in MongoDB",
                    "inserted_id": str(result.inserted_id),
                    "item": {
                        "itemId": item_id,
                        "itemUuid": item_uuid,
                        "itemHash": item_hash,
                        "itemName": item_name,
                        "itemDescription": item_description,
                    },
                }
            ),
            201,
        )
    except (ValueError, PyMongoError) as exc:
        return jsonify({"error": f"Database Error: {str(exc)}"}), 500


@app.route("/success", methods=["GET"])
def success():
    return render_template("success.html")


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
