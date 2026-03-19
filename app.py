import os
import requests
import sqlite3
from flask import Flask, render_template, request, jsonify, redirect, session
from dotenv import load_dotenv

# Load API key
load_dotenv()
GROQ_API_KEY = os.getenv("GROQ_API_KEY")

app = Flask(__name__)
app.secret_key = "chatmania_secret"

def init_db():
    conn = sqlite3.connect("chat.db")
    cur = conn.cursor()

    cur.execute("""
    CREATE TABLE IF NOT EXISTS users(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT,
        password TEXT
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS chats(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT,
        message TEXT
    )
    """)

    conn.commit()
    conn.close()

init_db()


def get_ai_reply(message):

    url = "https://api.groq.com/openai/v1/chat/completions"

    headers = {
        "Authorization": f"Bearer {GROQ_API_KEY}",
        "Content-Type": "application/json"
    }

    payload = {
        "model": "llama-3.3-70b-versatile",
        "messages": [
            {"role": "system", "content": "You are a helpful AI assistant."},
            {"role": "user", "content": message}
        ],
        "temperature": 0.7,
        "max_tokens": 200
    }

    try:
        response = requests.post(url, headers=headers, json=payload)

        if response.status_code == 200:
            data = response.json()
            return data["choices"][0]["message"]["content"]

        else:
            return f"API Error: {response.text}"

    except Exception as e:
        return f"Server Error: {str(e)}"


@app.route("/", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        username = request.form["username"]
        password = request.form["password"]

        conn = sqlite3.connect("chat.db")
        cur = conn.cursor()

        cur.execute(
            "SELECT * FROM users WHERE username=? AND password=?",
            (username, password)
        )

        user = cur.fetchone()
        conn.close()

        if user:
            session["user"] = username
            return redirect("/chat")
        else:
            return "Invalid username or password"

    return render_template("login.html")

@app.route("/signup", methods=["GET", "POST"])
def signup():

    if request.method == "POST":

        username = request.form["username"]
        password = request.form["password"]

        conn = sqlite3.connect("chat.db")
        cur = conn.cursor()

        cur.execute(
            "INSERT INTO users(username,password) VALUES(?,?)",
            (username, password)
        )

        conn.commit()
        conn.close()

        return redirect("/")

    return render_template("signup.html")

@app.route("/chat")
def chat():

    if "user" not in session:
        return redirect("/")

    return render_template("chat.html")


@app.route("/chat", methods=["POST"])
def chatbot():

    data = request.json
    user_message = data["message"]

    ai_reply = get_ai_reply(user_message)

    conn = sqlite3.connect("chat.db")
    cur = conn.cursor()

    cur.execute(
        "INSERT INTO chats(username,message) VALUES(?,?)",
        (session["user"], user_message)
    )

    conn.commit()
    conn.close()

    return jsonify({"reply": ai_reply})

@app.route("/history")
def history():

    conn = sqlite3.connect("chat.db")
    cur = conn.cursor()

    cur.execute(
        "SELECT message FROM chats WHERE username=?",
        (session["user"],)
    )

    rows = cur.fetchall()
    conn.close()

    return jsonify([r[0] for r in rows])
@app.route("/logout")
def logout():

    session.clear()

    return redirect("/")

if __name__ == "__main__":
    app.run(debug=True)