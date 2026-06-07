import csv
import io
from flask import Flask, request, render_template

app = Flask(__name__)

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/upload", methods=["POST"])
def upload():
    file = request.files["csvFile"]
    lines = file.read().decode("utf-8").splitlines()

    # Row 1: metadata
    meta = {}
    for part in lines[0].split(","):
        if "=" in part:
            key, value = part.split("=", 1)
            meta[key.strip()] = value.strip()

    # Row 2+: header + data
    reader = csv.DictReader(lines[1:])
    buffers = [dict(row) for row in reader]

    return render_template("result.html", meta=meta, buffers=buffers)

if __name__ == "__main__":
    app.run(debug=True)
