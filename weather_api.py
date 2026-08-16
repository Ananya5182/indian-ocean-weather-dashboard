import requests
import json


# ============================================================
# API ENDPOINTS
# ============================================================

MARINE_API = "https://marine-api.open-meteo.com/v1/marine"
WEATHER_API = "https://api.open-meteo.com/v1/forecast"


# ============================================================
# GET WEATHER + MARINE DATA
# ============================================================

def get_weather_data(latitude, longitude, forecast_days=3):

    # --------------------------------------------------------
    # MARINE PARAMETERS
    # --------------------------------------------------------

    marine_parameters = {
        "latitude": latitude,
        "longitude": longitude,

        "hourly": ",".join([
            "wave_height",
            "wave_direction",
            "wave_period",

            "wind_wave_height",
            "wind_wave_direction",
            "wind_wave_period",

            "swell_wave_height",
            "swell_wave_direction",
            "swell_wave_period",

            "ocean_current_velocity",
            "ocean_current_direction",

            "sea_surface_temperature",
            "sea_level_height_msl"
        ]),

        "forecast_days": forecast_days,

        # Prefer ocean grid cells
        "cell_selection": "sea",

        "timezone": "GMT"
    }


    # --------------------------------------------------------
    # ATMOSPHERIC WEATHER PARAMETERS
    # --------------------------------------------------------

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


    # ========================================================
    # CALL MARINE API
    # ========================================================

    marine_response = requests.get(
        MARINE_API,
        params=marine_parameters,
        timeout=30
    )

    marine_response.raise_for_status()

    marine_data = marine_response.json()


    # ========================================================
    # CALL WEATHER API
    # ========================================================

    weather_response = requests.get(
        WEATHER_API,
        params=weather_parameters,
        timeout=30
    )

    weather_response.raise_for_status()

    weather_data = weather_response.json()


    # ========================================================
    # RETURN COMBINED DATA
    # ========================================================

    return {
        "location": {
            "latitude": latitude,
            "longitude": longitude
        },

        "marine": marine_data,

        "weather": weather_data
    }


# ============================================================
# MAIN PROGRAM
# ============================================================

if __name__ == "__main__":

    # Example location
    # Arabian Sea
    latitude = 15.0
    longitude = 72.0

    print("\nFetching weather data...")
    print("--------------------------------")

    try:

        data = get_weather_data(
            latitude,
            longitude,
            forecast_days=3
        )

        print("Data received successfully!")

        print("\nLocation:")
        print(
            data["location"]["latitude"],
            data["location"]["longitude"]
        )

        print("\nMarine variables:")
        print(
            list(
                data["marine"]["hourly"].keys()
            )
        )

        print("\nWeather variables:")
        print(
            list(
                data["weather"]["hourly"].keys()
            )
        )


        # ----------------------------------------------------
        # SHOW FIRST FORECAST HOUR
        # ----------------------------------------------------

        print("\n--------------------------------")
        print("FIRST FORECAST HOUR")
        print("--------------------------------")

        marine = data["marine"]["hourly"]
        weather = data["weather"]["hourly"]

        print(
            "Time:",
            marine["time"][0]
        )

        print(
            "Air Temperature:",
            weather["temperature_2m"][0],
            "°C"
        )

        print(
            "Wind Speed:",
            weather["wind_speed_10m"][0],
            "knots"
        )

        print(
            "Wind Direction:",
            weather["wind_direction_10m"][0],
            "°"
        )

        print(
            "Wind Gust:",
            weather["wind_gusts_10m"][0],
            "knots"
        )

        print(
            "Wave Height:",
            marine["wave_height"][0],
            "m"
        )

        print(
            "Wave Direction:",
            marine["wave_direction"][0],
            "°"
        )

        print(
            "Wave Period:",
            marine["wave_period"][0],
            "seconds"
        )

        print(
            "Ocean Current:",
            marine["ocean_current_velocity"][0],
            "km/h"
        )

        print(
            "Current Direction:",
            marine["ocean_current_direction"][0],
            "°"
        )

        print(
            "Sea Surface Temperature:",
            marine["sea_surface_temperature"][0],
            "°C"
        )

        print(
            "Sea Level:",
            marine["sea_level_height_msl"][0],
            "m"
        )

        print(
            "Pressure:",
            weather["pressure_msl"][0],
            "hPa"
        )

        print(
            "Humidity:",
            weather["relative_humidity_2m"][0],
            "%"
        )

        print(
            "Visibility:",
            weather["visibility"][0],
            "m"
        )


        # ----------------------------------------------------
        # SAVE COMPLETE RESPONSE
        # ----------------------------------------------------

        with open(
            "weather_data.json",
            "w",
            encoding="utf-8"
        ) as file:

            json.dump(
                data,
                file,
                indent=4
            )


        print("\n--------------------------------")
        print("Complete data saved to:")
        print("weather_data.json")
        print("--------------------------------")


    except requests.exceptions.RequestException as error:

        print("\nAPI request failed:")
        print(error)


    except Exception as error:

        print("\nUnexpected error:")
        print(error)