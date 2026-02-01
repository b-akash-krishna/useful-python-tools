"""
Flask-based web UI for the password generator.
Run with:
    python password_gui_flask.py
Then open http://127.0.0.1:5000/
"""
from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
from password_generator import generate_password

app = Flask(__name__)
app.secret_key = "dev-secret-key"  # change for production


@app.route("/", methods=["GET", "POST"])
def index():
    password = None
    form = {
        "length": 12,
        "uppercase": True,
        "numbers": True,
        "special": True,
    }

    if request.method == "POST":
        # Read and validate inputs
        try:
            length = int(request.form.get("length", 12))
            if not (1 <= length <= 256):
                raise ValueError("Length must be between 1 and 256")
            form["length"] = length
        except ValueError as e:
            flash(str(e), "error")
            return redirect(url_for("index"))

        form["uppercase"] = bool(request.form.get("uppercase"))
        form["numbers"] = bool(request.form.get("numbers"))
        form["special"] = bool(request.form.get("special"))

        password = generate_password(
            length=form["length"],
            use_uppercase=form["uppercase"],
            use_numbers=form["numbers"],
            use_special_chars=form["special"],
        )

    return render_template("index.html", password=password, form=form)


@app.route("/api/generate", methods=["POST"])
def api_generate():
    data = request.get_json() or {}
    try:
        length = int(data.get("length", 12))
        if not (1 <= length <= 256):
            return jsonify({"error": "Length must be between 1 and 256"}), 400
    except (ValueError, TypeError):
        return jsonify({"error": "Invalid length"}), 400

    password = generate_password(
        length=length,
        use_uppercase=bool(data.get("uppercase", True)),
        use_numbers=bool(data.get("numbers", True)),
        use_special_chars=bool(data.get("special", True)),
    )

    return jsonify({"password": password})


if __name__ == "__main__":
    app.run(debug=True)
