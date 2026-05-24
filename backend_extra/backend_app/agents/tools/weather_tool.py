# backend_app/tools/weather_tool.py

from langchain.tools import tool
import requests

@tool
def check_weather(latitude: float, longitude: float) -> dict:
    """
    Check current weather conditions at a location.
    Returns weather condition, temperature, and if outdoor activities are suitable.

    Args:
        latitude: Location latitude
        longitude: Location longitude
    """
    import os
    api_key = os.environ.get("WEATHER_API_KEY")
    url = f"https://api.openweathermap.org/data/2.5/weather"

    params = {
        'lat': latitude,
        'lon': longitude,
        'appid': api_key,
        'units': 'metric'
    }

    try:
        response = requests.get(url, params=params, timeout=5)
        data = response.json()
        print(data)

        if response.status_code == 200:
            weather = data['weather'][0]['main'].lower()
            temp = data['main']['temp']

            # Determine if outdoor friendly
            bad_weather = ['rain', 'thunderstorm', 'snow', 'drizzle']
            is_outdoor_friendly = (weather not in bad_weather) and (5 < temp < 40)

            return {
                'condition': weather,
                'temperature': temp,
                'is_outdoor_friendly': is_outdoor_friendly,
                'description': data['weather'][0]['description'],
                'humidity': data['main']['humidity']
            }
        else:
            return {'error': 'Weather API failed', 'is_outdoor_friendly': True}

    except Exception as e:
        return {'error': str(e), 'is_outdoor_friendly': True}

@tool
def check_forecast(latitude: float, longitude: float, hours_ahead: int = 3) -> dict:
    """
    Check weather forecast for next few hours.

    Args:
        latitude: Location latitude
        longitude: Location longitude
        hours_ahead: How many hours ahead to check (default 3)
    """
    import os
    api_key = os.environ.get("WEATHER_API_KEY")
    url = f"https://api.openweathermap.org/data/2.5/forecast"

    params = {
        'lat': latitude,
        'lon': longitude,
        'appid': api_key,
        'units': 'metric',
        'cnt': hours_ahead  # number of 3-hour forecasts
    }

    try:
        response = requests.get(url, params=params, timeout=5)
        data = response.json()

        if response.status_code == 200:
            forecasts = []
            for item in data['list'][:hours_ahead]:
                forecasts.append({
                    'time': item['dt_txt'],
                    'condition': item['weather'][0]['main'].lower(),
                    'temp': item['main']['temp'],
                    'description': item['weather'][0]['description']
                })

            return {'forecasts': forecasts}
        else:
            return {'error': 'Forecast API failed'}

    except Exception as e:
        return {'error': str(e)}