import os
import requests

from django.shortcuts import render


def get_aqi_status(index):
    statuses = {
        1: "Good",
        2: "Moderate",
        3: "Unhealthy for Sensitive Groups",
        4: "Unhealthy",
        5: "Very Unhealthy",
        6: "Hazardous",
    }
    return statuses.get(index, "Unavailable")


def get_uv_status(uv):
    if uv is None:
        return "Unavailable"
    if uv <= 2:
        return "Low"
    elif uv <= 5:
        return "Moderate"
    elif uv <= 7:
        return "High"
    elif uv <= 10:
        return "Very High"
    return "Extreme"


def generate_weather_alerts(weather, hourly_forecast):
    alerts = []

    if weather["uv"] is not None and weather["uv"] > 7:
        alerts.append({
            "type": "warning",
            "title": "High UV Alert",
            "message": "UV levels are very high. Seek shade and use sun protection."
        })

    if weather["wind"] is not None and weather["wind"] > 40:
        alerts.append({
            "type": "warning",
            "title": "Strong Wind Alert",
            "message": "Strong winds are expected. Take care outdoors."
        })

    if weather["temperature"] is not None and weather["temperature"] > 35:
        alerts.append({
            "type": "warning",
            "title": "High Temperature",
            "message": "It is very warm. Stay hydrated and take breaks in a cool place."
        })

    rain_expected = any(
        "rain" in hour["condition"].lower()
        or "shower" in hour["condition"].lower()
        or "drizzle" in hour["condition"].lower()
        for hour in hourly_forecast
    )

    if rain_expected:
        alerts.append({
            "type": "info",
            "title": "Rain Expected",
            "message": "Rain may occur in the upcoming hours. Consider carrying an umbrella."
        })

    if not alerts:
        alerts.append({
            "type": "good",
            "title": "Weather Looks Calm",
            "message": "No major conditions were detected by the current project alert rules."
        })

    return alerts


def index(request):
    weather = None
    hourly_forecast = []
    daily_forecast = []
    air_quality = None
    alerts = []
    error = None

    if request.method == "POST":
        city = request.POST.get("city", "").strip()
        api_key = os.getenv("WEATHER_API_KEY")

        if not city:
            error = "Please enter a city name."

        elif not api_key:
            error = "Weather service is not configured."

        else:
            url = "https://api.weatherapi.com/v1/forecast.json"

            try:
                response = requests.get(
                    url,
                    params={
                        "key": api_key,
                        "q": city,
                        "days": 3,
                        "aqi": "yes"
                    },
                    timeout=15
                )

                data = response.json()

                if response.ok and "error" not in data:
                    current = data["current"]
                    location = data["location"]

                    uv = current.get("uv")

                    weather = {
                        "city": location["name"],
                        "country": location["country"],
                        "temperature": current["temp_c"],
                        "humidity": current["humidity"],
                        "wind": current["wind_kph"],
                        "condition": current["condition"]["text"],
                        "icon": current["condition"]["icon"],
                        "visibility": current.get("vis_km"),
                        "pressure": current.get("pressure_mb"),
                        "uv": uv,
                        "uv_status": get_uv_status(uv)
                    }

                    air = current.get("air_quality") or {}
                    aqi_index = air.get("us-epa-index")

                    if aqi_index is not None:
                        air_quality = {
                            "index": aqi_index,
                            "status": get_aqi_status(aqi_index),
                            "pm25": air.get("pm2_5"),
                            "pm10": air.get("pm10")
                        }

                    all_hours = []

                    for day in data["forecast"]["forecastday"]:
                        all_hours.extend(day["hour"])

                        daily_forecast.append({
                            "date": day["date"],
                            "max_temp": day["day"]["maxtemp_c"],
                            "min_temp": day["day"]["mintemp_c"],
                            "condition": day["day"]["condition"]["text"],
                            "icon": day["day"]["condition"]["icon"]
                        })

                    local_time = location["localtime"]

                    upcoming = [
                        hour for hour in all_hours
                        if hour["time"] >= local_time
                    ]

                    for hour in upcoming[:6]:
                        hourly_forecast.append({
                            "time": hour["time"].split(" ")[1],
                            "temperature": hour["temp_c"],
                            "condition": hour["condition"]["text"],
                            "icon": hour["condition"]["icon"]
                        })

                    alerts = generate_weather_alerts(
                        weather,
                        hourly_forecast
                    )

                else:
                    error = data.get("error", {}).get(
                        "message",
                        "Unable to retrieve weather information."
                    )

            except requests.Timeout:
                error = "Weather service timed out. Please try again."

            except requests.RequestException:
                error = "Unable to connect. Please try again."

            except (ValueError, KeyError, TypeError):
                error = "Invalid weather information received."

    return render(
        request,
        "index.html",
        {
            "weather": weather,
            "hourly_forecast": hourly_forecast,
            "daily_forecast": daily_forecast,
            "air_quality": air_quality,
            "alerts": alerts,
            "error": error
        }
    )
