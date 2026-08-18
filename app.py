from flask import Flask, render_template, request, redirect, url_for, session, flash
import json
from difflib import get_close_matches

app = Flask(__name__)
app.secret_key = "super_secret_key"

# ------------------ Helper Functions ------------------

def load_languages():
    try:
        with open("languages.json", "r", encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return {"english": [], "kannada": []}

def add_word(word):
    langs = load_languages()
    # Detect language
    if all('a' <= c <= 'z' for c in word):
        langs["english"].append(word)
    elif any('\u0C80' <= c <= '\u0CFF' for c in word):  # Kannada Unicode range
        langs["kannada"].append(word)
    else:
        return False  # not recognized

    with open("languages.json", "w", encoding="utf-8") as f:
        json.dump(langs, f, ensure_ascii=False, indent=2)
    return True


# ------------------ Routes ------------------

@app.route("/", methods=["GET", "POST"])
def login():
    USERS = {"Sneha": "sneha@19", "Rekha": "rekha@123", "Admin": "admin@123"}

    if request.method == "POST":
        u = request.form["username"].strip()
        p = request.form["password"].strip()
        if u in USERS and USERS[u] == p:
           session["user"] = u
           session.pop("language", None)  # reset previous language choice
           return redirect(url_for("select_language"))  # go to Choose Language page first

        return render_template("index.html", error="Invalid credentials")
    return render_template("index.html")

@app.route("/select_language", methods=["GET", "POST"])
def select_language():
    if "user" not in session:
        return redirect(url_for("login"))

    if request.method == "POST":
        selected_lang = request.form.get("language")
        if selected_lang in ["english", "kannada"]:
            session["language"] = selected_lang
            return redirect(url_for("dashboard"))

    return render_template("select_language.html", username=session.get("user"))

@app.route("/dashboard")
def dashboard():
    if "user" not in session:
        return redirect(url_for("login"))
    if "language" not in session:
        return redirect(url_for("select_language"))
    return render_template("dashboard.html", username=session["user"], language=session["language"])


@app.route("/switch_language", methods=["GET"])
def switch_language():
    if "user" not in session:
        return redirect(url_for("login"))

    # Toggle between English and Kannada automatically
    current = session.get("language", "english")
    session["language"] = "kannada" if current == "english" else "english"

    flash(f"🌐 Switched to {session['language'].capitalize()}!")

    # Redirect back to where the user was (Add Word / Check Word / Dashboard)
    return redirect(request.referrer or url_for("dashboard"))



@app.route("/add_word_page", methods=["GET", "POST"])
def add_word_page():
    if "user" not in session:
        return redirect(url_for("login"))
    if "language" not in session:
        return redirect(url_for("select_language"))

    message = None
    status = "neutral"
    current_lang = session["language"]  # ✅ Get the selected language

    if request.method == "POST":
        w = request.form["word"].strip()

        if not w:
            message = "⚠️ Please enter a word."
            status = "error"
        elif not w.isalpha():
            message = "❌ Invalid input — only letters are allowed."
            status = "error"
        else:
            langs = load_languages()
            all_words = langs[current_lang]

            if w.lower() in [x.lower() for x in all_words]:
                message = f"'{w}' already exists in the {current_lang.capitalize()} dictionary!"
                status = "error"
            else:
                langs[current_lang].append(w)
                message = f"✅ '{w}' added successfully! ({current_lang.capitalize()})"
                status = "success"

                with open("languages.json", "w", encoding="utf-8") as f:
                    json.dump(langs, f, ensure_ascii=False, indent=2)

    return render_template("add_word.html", message=message, status=status, language=current_lang)


# ✅ FIXED — consistent with check_word.html template (message/status/suggestions)
@app.route("/check_word_page", methods=["GET", "POST"])
def check_word_page():
    if "user" not in session:
        return redirect(url_for("login"))
    if "language" not in session:
        return redirect(url_for("select_language"))

    message = None
    status = "neutral"
    suggestions = []
    current_lang = session["language"]
    langs = load_languages()

    if request.method == "POST":
        w = request.form["word"].strip()

        if not w:
            message = "⚠️ Please enter a word."
            status = "error"
        elif not w.isalpha():
            message = "❌ Invalid input — only letters are allowed."
            status = "error"
        elif w.lower() in [x.lower() for x in langs[current_lang]]:
            message = f"✅ '{w}' is correct! ({current_lang.capitalize()})"
            status = "success"
        else:
            suggestions = get_close_matches(w, langs[current_lang], n=2, cutoff=0.7)
            if suggestions:
                message = f"❌ '{w}' not found. Did you mean '{suggestions[0]}'?"
            else:
                message = f"❌ '{w}' is not found in {current_lang.capitalize()} dictionary."
            status = "error"

    return render_template(
        "check_word.html",
        message=message,
        status=status,
        suggestions=suggestions,
        session=session
    )


@app.route("/logout")
def logout():
    session.pop("user", None)
    return redirect(url_for("login"))


if __name__ == "__main__":
    app.run(debug=True)