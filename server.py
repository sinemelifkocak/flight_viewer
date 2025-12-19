from flask import Flask, request, jsonify
import json

app = Flask(__name__)
DATA_FILE = "ucus_log.json"

def load_data():
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

@app.route("/get_iha", methods=["POST"])
def get_iha():
    data = request.json
    if not data or "takim_numarasi" not in data:
        return jsonify({"error": "takim_numarasi eksik"}), 400

    takim_no = int(data["takim_numarasi"])
    json_data = load_data()

    points = []

    for paket in json_data:
        for k in paket.get("konumBilgileri", []):
            if k["takim_numarasi"] == takim_no:
                points.append({
                    "iha_enlem": k["iha_enlem"],
                    "iha_boylam": k["iha_boylam"],
                    "iha_irtifa": k.get("iha_irtifa",0),
                    "iha_hizi": k.get("iha_hizi",0),
                    "iha_yonelme": k.get("iha_yonelme",0)
                })

    return jsonify(points)

if __name__ == "__main__":
    print("Flask çalışıyor → http://127.0.0.1:5000")
    app.run(debug=True)

