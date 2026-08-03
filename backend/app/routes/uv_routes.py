import os
import requests
from flask import Blueprint, jsonify, request
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Create a Blueprint for UV related routes
uv_bp = Blueprint("uv_bp", __name__)


def get_uv_level_and_color(uv_index):
    """
    Determine the UV risk level and corresponding color based on the UV index.
    """
    if uv_index <= 2:
        return "Low", "green"
    elif uv_index <= 5:
        return "Moderate", "yellow"
    elif uv_index <= 7:
        return "High", "orange"
    elif uv_index <= 10:
        return "Very High", "red"
    else:
        return "Extreme", "purple"


def get_uv_alert(uv_index):
    """
    Generate a human-readable alert message based on the UV index.
    """
    if uv_index <= 2:
        return "Low UV. Minimal protection required for most people."
    elif uv_index <= 5:
        return "Moderate UV. Use sunscreen if you are outside for long periods."
    elif uv_index <= 7:
        return "High UV. Your skin can be damaged quickly. Wear sunscreen and find shade."
    elif uv_index <= 10:
        return "Very High UV. Skin damage can happen very fast. Find shade now."
    else:
        return "Extreme UV. Avoid direct sunlight immediately and use full protection."


@uv_bp.route("/api/uv", methods=["GET"])
def get_uv():
    """
    Endpoint to retrieve UV data for a given location.

    Example request:
    /api/uv?lat=-37.81&lon=144.96
    """

    # Get query parameters from the request
    lat = request.args.get("lat")
    lon = request.args.get("lon")

    # Check if parameters are missing
    if not lat or not lon:
        return jsonify({
            "error": "lat and lon are required"
        }), 400

    # Validate that parameters are numeric
    try:
        lat = float(lat)
        lon = float(lon)
    except ValueError:
        return jsonify({
            "error": "lat and lon must be valid numbers"
        }), 400

    # Read API key from environment variables
    api_key = os.getenv("OPENWEATHER_API_KEY")

    if not api_key:
        return jsonify({
            "error": "Missing OPENWEATHER_API_KEY in environment variables"
        }), 500

    try:
        # Call OpenWeather One Call API 3.0
        url = "https://api.openweathermap.org/data/3.0/onecall"
        params = {
            "lat": lat,
            "lon": lon,
            "appid": api_key,
            "exclude": "minutely,hourly,daily,alerts",
            "units": "metric"
        }

        response = requests.get(url, params=params, timeout=10)

        # Handle HTTP errors from the external API
        if response.status_code != 200:
            return jsonify({
                "error": "Unable to fetch UV data from external API"
            }), 502

        data = response.json()

        # OpenWeather returns UV index in current.uvi
        current_data = data.get("current", {})
        uv_index = current_data.get("uvi")

        if uv_index is None:
            return jsonify({
                "error": "No UV data available"
            }), 404

        level, color = get_uv_level_and_color(uv_index)
        alert = get_uv_alert(uv_index)

        return jsonify({
            "latitude": lat,
            "longitude": lon,
            "uv_index": uv_index,
            "level": level,
            "color": color,
            "alert": alert
        }), 200

    except requests.exceptions.Timeout:
        return jsonify({
            "error": "External API request timed out"
        }), 504

    except requests.exceptions.RequestException:
        return jsonify({
            "error": "Unable to fetch UV data"
        }), 500

    except Exception:
        return jsonify({
            "error": "Unexpected server error while processing UV data"
        }), 500