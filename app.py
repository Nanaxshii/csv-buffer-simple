import csv
import json
import re
import copy
from flask import Flask, request, render_template

app = Flask(__name__)

with open("map.json", encoding="utf-8") as f:
    MAP_TEMPLATE = json.load(f)

with open("field_map.json", encoding="utf-8") as f:
    FIELD_MAP = json.load(f)

def fill_template(obj, row):
    if isinstance(obj, str):
        def replacer(m):
            key = m.group(1)
            return row.get(key, m.group(0))
        return re.sub(r"\{\{([^}]+)\}\}", replacer, obj)
    elif isinstance(obj, dict):
        return {k: fill_template(v, row) for k, v in obj.items()}
    elif isinstance(obj, list):
        return [fill_template(item, row) for item in obj]
    return obj

def set_nested(obj, path, value):
    """Set value in nested dict using dot-path, handles array[index] notation."""
    import re
    parts = re.split(r'\.(?![^\[]*\])', path)
    for part in parts[:-1]:
        m = re.match(r'^(\w+)\[(\d+)\]$', part)
        if m:
            key, idx = m.group(1), int(m.group(2))
            obj.setdefault(key, [])
            while len(obj[key]) <= idx:
                obj[key].append({})
            obj = obj[key][idx]
        else:
            obj = obj.setdefault(part, {})
    last = parts[-1]
    m = re.match(r'^(\w+)\[(\d+)\]$', last)
    if m:
        key, idx = m.group(1), int(m.group(2))
        obj.setdefault(key, [])
        while len(obj[key]) <= idx:
            obj[key].append({})
        obj[key][idx] = value
    else:
        obj[last] = value

CATEGORIES = {
    "Organization Info": [k for k in FIELD_MAP if k.startswith("organizationInformation.organizationId") or k.startswith("organizationInformation.businessInformation.name") or k.startswith("organizationInformation.businessInformation.phone") or k.startswith("organizationInformation.businessInformation.website") or k.startswith("organizationInformation.businessInformation.time") or k.startswith("organizationInformation.businessInformation.merchant")],
    "Address": [k for k in FIELD_MAP if "address" in k],
    "Business Contact": [k for k in FIELD_MAP if "businessContact" in k],
    "Technical Contact": [k for k in FIELD_MAP if "technicalContact" in k],
    "Emergency Contact": [k for k in FIELD_MAP if "emergencyContact" in k],
    "Processor (VPC)": [k for k in FIELD_MAP if "processors.VPC" in k and "paymentTypes" not in k and "acquirer" not in k],
    "Acquirer": [k for k in FIELD_MAP if "acquirer" in k],
    "Payment Types": [k for k in FIELD_MAP if "paymentTypes" in k],
    "Payer Authentication": [k for k in FIELD_MAP if "payerAuthentication" in k],
}
MAPPED_CSV_FIELDS = set(FIELD_MAP.values())

def map_nested(row):
    result = {}
    for cyber_path, csv_field in FIELD_MAP.items():
        value = row.get(csv_field, "")
        if value != "":
            set_nested(result, cyber_path, value)
    return result

def map_table(row):
    """Return list of {category, cyber_field, csv_field, value} for table view."""
    rows = []
    for cat, keys in CATEGORIES.items():
        for cyber_path in keys:
            csv_field = FIELD_MAP[cyber_path]
            value = row.get(csv_field, "")
            rows.append({"category": cat, "cyber_field": cyber_path.split(".")[-1], "csv_field": csv_field, "value": value})
    return rows

def unmapped_fields(row):
    return {k: v for k, v in row.items() if k not in MAPPED_CSV_FIELDS and v != ""}

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/upload", methods=["POST"])
def upload():
    file = request.files["csvFile"]
    lines = file.read().decode("utf-8").splitlines()

    meta = {}
    data_start = 0
    if "=" in lines[0].split(",")[0]:
        for part in lines[0].split(","):
            if "=" in part:
                key, value = part.split("=", 1)
                meta[key.strip()] = value.strip()
        data_start = 1

    reader = csv.DictReader(lines[data_start:])
    records = []
    for row in reader:
        nested = map_nested(row)
        records.append({
            "raw": dict(row),
            "mapped_json": json.dumps(nested, ensure_ascii=False, indent=2),
            "table_rows": map_table(row),
            "unmapped": unmapped_fields(row),
        })

    return render_template("result.html", meta=meta, records=records)

if __name__ == "__main__":
    app.run(debug=True)
