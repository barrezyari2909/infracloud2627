from flask import Flask, jsonify, render_template, request
import requests

app = Flask(__name__)

# Nominatim (OpenStreetMap) eist een herkenbare User-Agent
HEADERS = {"User-Agent": "locatie-app-demo/1.0 yari.barrez@student.odisee.be"}


@app.route("/")
def index():
    return render_template("map.html")


@app.route("/api/ip-locatie")
def ip_locatie():
    """Fallback: grove locatie op basis van IP-adres (stad-niveau)."""
    ip = request.headers.get("X-Forwarded-For", request.remote_addr or "").split(",")[0].strip()
    if ip in ("127.0.0.1", "::1", ""):
        ip = ""
    try:
        r = requests.get(f"http://ip-api.com/json/{ip}", timeout=5)
        data = r.json()
    except requests.RequestException:
        return jsonify(error="IP-locatieservice niet bereikbaar"), 502

    if data.get("status") != "success":
        return jsonify(error="Locatie via IP niet gevonden"), 404
    return jsonify(lat=data["lat"], lon=data["lon"],
                   plaats=f'{data.get("city", "")}, {data.get("country", "")}')


@app.route("/api/adres")
def adres():
    """Reverse geocoding: coördinaten -> adres."""
    lat = request.args.get("lat", type=float)
    lon = request.args.get("lon", type=float)
    if lat is None or lon is None:
        return jsonify(error="lat en lon zijn verplicht"), 400
    try:
        r = requests.get(
            "https://nominatim.openstreetmap.org/reverse",
            params={"lat": lat, "lon": lon, "format": "jsonv2", "accept-language": "nl"},
            headers=HEADERS, timeout=5,
        )
        return jsonify(adres=r.json().get("display_name", "Onbekend adres"))
    except requests.RequestException:
        return jsonify(error="Adres opzoeken mislukt"), 502


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5555)