from flask import Flask, jsonify, render_template, request
import requests
 
app = Flask(__name__)
 
# Nominatim (OpenStreetMap) eist een herkenbare User-Agent
HEADERS = {"User-Agent": "locatie-app-demo/1.0 (yari.barrez@student.odisee.be)"}
 
 
@app.route("/")
def index():
    return render_template("weer.html")
 
 
@app.route("/api/ip-locatie")
def ip_locatie():
    """Fallback: grove locatie op basis van IP-adres (stad-niveau)."""
    # Achter een proxy staat het echte IP in X-Forwarded-For
    ip = request.headers.get("X-Forwarded-For", request.remote_addr or "").split(",")[0].strip()
    # Lokaal (127.0.0.1) kan ip-api het IP niet bepalen -> leeg laten = IP van de server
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
 
 
WEERCODES = {
    0: "Onbewolkt", 1: "Overwegend helder", 2: "Half bewolkt", 3: "Bewolkt",
    45: "Mist", 48: "Rijpmist",
    51: "Lichte motregen", 53: "Motregen", 55: "Zware motregen",
    61: "Lichte regen", 63: "Regen", 65: "Zware regen",
    71: "Lichte sneeuw", 73: "Sneeuw", 75: "Zware sneeuw",
    80: "Lichte buien", 81: "Buien", 82: "Zware buien",
    95: "Onweer", 96: "Onweer met hagel", 99: "Zwaar onweer met hagel",
}
 
 
@app.route("/api/weer")
def weer():
    """Huidig weer + verwachting voor 3 dagen via Open-Meteo (geen sleutel nodig)."""
    lat = request.args.get("lat", type=float)
    lon = request.args.get("lon", type=float)
    if lat is None or lon is None:
        return jsonify(error="lat en lon zijn verplicht"), 400
    try:
        r = requests.get(
            "https://api.open-meteo.com/v1/forecast",
            params={
                "latitude": lat, "longitude": lon, "timezone": "auto", "forecast_days": 3,
                "current": "temperature_2m,apparent_temperature,relative_humidity_2m,"
                           "precipitation,weather_code,wind_speed_10m",
                "daily": "temperature_2m_max,temperature_2m_min,"
                         "precipitation_probability_max,weather_code",
            },
            timeout=5,
        )
        d = r.json()
    except (requests.RequestException, ValueError) as e:
        app.logger.error("Open-Meteo niet bereikbaar: %r", e)
        return jsonify(error=f"Open-Meteo niet bereikbaar: {e}"), 502
 
    if "current" not in d or "daily" not in d:
        # Open-Meteo geeft bij een fout {"error": true, "reason": "..."} terug
        reden = d.get("reason", "onbekende reden")
        app.logger.error("Open-Meteo gaf een fout: %s", d)
        return jsonify(error=f"Open-Meteo weigerde het verzoek: {reden}"), 502
    nu, dag = d["current"], d["daily"]
 
    return jsonify(
        nu={
            "temp": nu["temperature_2m"],
            "voelt_als": nu["apparent_temperature"],
            "vocht": nu["relative_humidity_2m"],
            "neerslag": nu["precipitation"],
            "wind": nu["wind_speed_10m"],
            "omschrijving": WEERCODES.get(nu["weather_code"], "Onbekend"),
        },
        dagen=[
            {
                "datum": dag["time"][i],
                "min": dag["temperature_2m_min"][i],
                "max": dag["temperature_2m_max"][i],
                "regenkans": dag["precipitation_probability_max"][i],
                "omschrijving": WEERCODES.get(dag["weather_code"][i], "Onbekend"),
            }
            for i in range(len(dag["time"]))
        ],
    )
 
 
if __name__ == "__main__":
    app.run()
 