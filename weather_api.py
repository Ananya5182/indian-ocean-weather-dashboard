import requests


MARINE_API = "https://marine-api.open-meteo.com/v1/marine"
WEATHER_API = "https://api.open-meteo.com/v1/forecast"


def get_weather_data(latitude, longitude, forecast_days=3):

    marine_parameters = {
        "latitude": latitude,
        "longitude": longitude,

        "hourly": ",".join([
            "wave_height",
            "wave_direction",
            "wave_period",
            "swell_wave_height",
            "swell_wave_direction",
            "ocean_current_velocity",
            "ocean_current_direction",
            "sea_surface_temperature",
            "sea_level_height_msl"
        ]),

        "forecast_days": forecast_days,
        "cell_selection": "sea",
        "timezone": "GMT"
    }

    weather_parameters = {
        "latitude": latitude,
        "longitude": longitude,

        "hourly": ",".join([
            "temperature_2m",
            "relative_humidity_2m",
            "wind_speed_10m",
            "wind_direction_10m",
            "wind_gusts_10m",
            "precipitation",
            "pressure_msl",
            "cloud_cover",
            "visibility",
            "weather_code"
        ]),

        "forecast_days": forecast_days,
        "wind_speed_unit": "kn",
        "timezone": "GMT"
    }

    marine_response = requests.get(
        MARINE_API,
        params=marine_parameters,
        timeout=30
    )

    marine_response.raise_for_status()

    weather_response = requests.get(
        WEATHER_API,
        params=weather_parameters,
        timeout=30
    )

    weather_response.raise_for_status()

    return {
        "location": {
            "latitude": latitude,
            "longitude": longitude
        },

        "marine": marine_response.json(),

        "weather": weather_response.json()
    }


def get_map_data(
    latitudes,
    longitudes,
    forecast_days=1
):

    """
    Fetch weather data for multiple locations.

    Used by the dashboard to create
    an interactive weather map.
    """

    marine_parameters = {
        "latitude": ",".join(
            map(str, latitudes)
        ),

        "longitude": ",".join(
            map(str, longitudes)
        ),

        "hourly": ",".join([
            "wave_height",
            "wave_direction",
            "wave_period",
            "ocean_current_velocity",
            "ocean_current_direction",
            "sea_surface_temperature",
            "sea_level_height_msl"
        ]),

        "forecast_days": forecast_days,

        "cell_selection": "sea",

        "timezone": "GMT"
    }


    weather_parameters = {
        "latitude": ",".join(
            map(str, latitudes)
        ),

        "longitude": ",".join(
            map(str, longitudes)
        ),

        "hourly": ",".join([
            "temperature_2m",
            "wind_speed_10m",
            "wind_direction_10m",
            "wind_gusts_10m",
            "pressure_msl",
            "cloud_cover"
        ]),

        "forecast_days": forecast_days,

        "wind_speed_unit": "kn",

        "timezone": "GMT"
    }


    marine_response = requests.get(
        MARINE_API,
        params=marine_parameters,
        timeout=60
    )

    marine_response.raise_for_status()


    weather_response = requests.get(
        WEATHER_API,
        params=weather_parameters,
        timeout=60
    )

    weather_response.raise_for_status()


    marine_data = marine_response.json()

    weather_data = weather_response.json()


    # Open-Meteo returns a list when
    # multiple coordinates are requested.

    if isinstance(marine_data, dict):
        marine_data = [marine_data]

    if isinstance(weather_data, dict):
        weather_data = [weather_data]


    result = []


    for i in range(len(latitudes)):

        marine = marine_data[i]["hourly"]

        weather = weather_data[i]["hourly"]


        result.append({

            "latitude": latitudes[i],

            "longitude": longitudes[i],

            "time": marine["time"][0],

            # Atmospheric
            "temperature":
                weather["temperature_2m"][0],

            "wind_speed":
                weather["wind_speed_10m"][0],

            "wind_direction":
                weather["wind_direction_10m"][0],

            "wind_gust":
                weather["wind_gusts_10m"][0],

            "pressure":
                weather["pressure_msl"][0],

            "cloud_cover":
                weather["cloud_cover"][0],

            # Marine
            "wave_height":
                marine["wave_height"][0],

            "wave_direction":
                marine["wave_direction"][0],

            "wave_period":
                marine["wave_period"][0],

            "current_speed":
                marine["ocean_current_velocity"][0],

            "current_direction":
                marine["ocean_current_direction"][0],

            "sea_temperature":
                marine["sea_surface_temperature"][0],

            "sea_level":
                marine["sea_level_height_msl"][0]
        })


    return result
def get_weather_forecast_grid(
    latitudes,
    longitudes,
    forecast_hours=24
):
    """
    Get hourly marine + atmospheric data
    for multiple ocean locations.

    Returns data for every forecast hour,
    rather than only the first hour.
    """

    marine_parameters = {
        "latitude": ",".join(map(str, latitudes)),
        "longitude": ",".join(map(str, longitudes)),

        "hourly": ",".join([
            "wave_height",
            "wave_direction",
            "wave_period",
            "ocean_current_velocity",
            "ocean_current_direction",
            "sea_surface_temperature"
        ]),

        "forecast_hours": forecast_hours,

        "cell_selection": "sea",

        "timezone": "GMT"
    }


    weather_parameters = {
        "latitude": ",".join(map(str, latitudes)),
        "longitude": ",".join(map(str, longitudes)),

        "hourly": ",".join([
            "temperature_2m",
            "wind_speed_10m",
            "wind_direction_10m",
            "wind_gusts_10m",
            "pressure_msl"
        ]),

        "forecast_hours": forecast_hours,

        "wind_speed_unit": "kn",

        "timezone": "GMT"
    }


    # -------------------------------------------------------
    # Marine API
    # -------------------------------------------------------

    marine_response = requests.get(
        MARINE_API,
        params=marine_parameters,
        timeout=60
    )

    marine_response.raise_for_status()

    marine_data = marine_response.json()


    # -------------------------------------------------------
    # Weather API
    # -------------------------------------------------------

    weather_response = requests.get(
        WEATHER_API,
        params=weather_parameters,
        timeout=60
    )

    weather_response.raise_for_status()

    weather_data = weather_response.json()


    # -------------------------------------------------------
    # Make sure multiple-location response is a list
    # -------------------------------------------------------

    if isinstance(marine_data, dict):
        marine_data = [marine_data]

    if isinstance(weather_data, dict):
        weather_data = [weather_data]


    # -------------------------------------------------------
    # Organize data by time
    # -------------------------------------------------------

    result = []

    times = marine_data[0]["hourly"]["time"]


    for t in range(len(times)):

        hour_data = []


        for i in range(len(latitudes)):

            marine = marine_data[i]["hourly"]

            weather = weather_data[i]["hourly"]


            hour_data.append({

                "latitude": latitudes[i],

                "longitude": longitudes[i],

                "wave_height":
                    marine["wave_height"][t],

                "wave_direction":
                    marine["wave_direction"][t],

                "wave_period":
                    marine["wave_period"][t],

                "current_speed":
                    marine["ocean_current_velocity"][t],

                "current_direction":
                    marine["ocean_current_direction"][t],

                "sea_temperature":
                    marine["sea_surface_temperature"][t],

                "temperature":
                    weather["temperature_2m"][t],

                "wind_speed":
                    weather["wind_speed_10m"][t],

                "wind_direction":
                    weather["wind_direction_10m"][t],

                "wind_gust":
                    weather["wind_gusts_10m"][t],

                "pressure":
                    weather["pressure_msl"][t]

            })


        result.append({

            "time": times[t],

            "points": hour_data

        })


    return result