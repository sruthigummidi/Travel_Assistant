
import os
import requests
import streamlit as st
from dotenv import load_dotenv
from groq import Groq

# ==========================================
# 1. CONFIGURATION
# ==========================================

load_dotenv()

api_key = os.getenv("groqapi")

st.set_page_config(
    page_title="AI Travel Assistant",
    page_icon="✈️",
    layout="wide"
)

st.markdown("""
<style>

/* Main application background */

.stApp {
    background: linear-gradient(
        135deg,
        #f0f9ff 0%,
        #ffffff 50%,
        #e0f2fe 100%
    );
}

/* Main content width */

.block-container {
    padding-top: 2rem;
    padding-bottom: 3rem;
    max-width: 1200px;
}

/* Main headings */

h1 {
    color: #075985 !important;
    font-weight: 800 !important;
    letter-spacing: -1px;
}

h2 {
    color: #0369a1 !important;
    font-weight: 700 !important;
}

h3 {
    color: #0284c7 !important;
}

/* Paragraph text */

p {
    color: #334155;
    line-height: 1.7;
}

/* Sidebar */

section[data-testid="stSidebar"] {
    background: linear-gradient(
        180deg,
        #0c4a6e,
        #075985
    );
}

section[data-testid="stSidebar"] * {
    color: white !important;
}

/* Input boxes */

.stTextInput input,
.stNumberInput input {
    border: 1px solid #bae6fd;
    border-radius: 10px;
    background-color: white;
    color: #0f172a;
}

/* Select boxes */

.stSelectbox div[data-baseweb="select"] {
    border-radius: 10px;
}

/* Buttons */

.stButton button {
    background: linear-gradient(
        90deg,
        #0284c7,
        #0369a1
    );
    color: white;
    border: none;
    border-radius: 10px;
    padding: 0.6rem 1rem;
    font-weight: 600;
    transition: all 0.3s ease;
}

/* Button hover */

.stButton button:hover {
    background: linear-gradient(
        90deg,
        #0369a1,
        #075985
    );
    color: white;
    transform: translateY(-2px);
    box-shadow: 0 5px 15px rgba(2,132,199,0.2);
}

/* Metric cards */

[data-testid="stMetric"] {
    background: white;
    padding: 20px;
    border-radius: 15px;
    border: 1px solid #bae6fd;
    box-shadow: 0 4px 12px rgba(15, 23, 42, 0.05);
}

/* Metric labels */

[data-testid="stMetricLabel"] {
    color: #0369a1 !important;
    font-weight: 600;
}

/* Metric values */

[data-testid="stMetricValue"] {
    color: #075985 !important;
    font-weight: 800;
}

/* Chat messages */

[data-testid="stChatMessage"] {
    background-color: white;
    border: 1px solid #e0f2fe;
    border-radius: 15px;
    padding: 12px;
    margin-bottom: 12px;
}

/* Chat input */

[data-testid="stChatInput"] {
    border-radius: 15px;
}

/* Horizontal divider */

hr {
    border-color: #bae6fd;
    margin-top: 25px;
    margin-bottom: 25px;
}

/* Info messages */

.stAlert {
    border-radius: 12px;
}

/* Download button */

.stDownloadButton button {
    border-radius: 10px;
    background-color: #0c4a6e;
    color: white;
}

/* Responsive layout */

@media (max-width: 768px) {
    .block-container {
        padding: 1rem;
    }

    h1 {
        font-size: 28px !important;
    }
}

</style>
""", unsafe_allow_html=True)


if not api_key:
    st.error("Groq API key not found. Check your .env file.")
    st.stop()

client = Groq(api_key=api_key)


# ==========================================
# 2. SYSTEM PROMPT
# ==========================================

SYSTEM_PROMPT = """
You are an intelligent AI Travel Assistant.

Your responsibilities:
1. Recommend tourist destinations.
2. Create day-wise travel itineraries.
3. Suggest transportation options.
4. Suggest accommodation types.
5. Provide travel safety tips.
6. Give packing suggestions.

Rules:
- Answer only travel-related questions.
- Keep answers simple and organized.
- Never invent real-time hotel or flight prices.
- Consider the user's travel preferences.
- Politely reject unrelated questions.
"""


# ==========================================
# 3. SESSION STATE
# ==========================================

if "messages" not in st.session_state:
    st.session_state.messages = []


# ==========================================
# 4. WEATHER FUNCTIONS
# ==========================================

def get_weather(city):

    try:

        # Get latitude and longitude

        geo_url = "https://geocoding-api.open-meteo.com/v1/search"

        geo_params = {
            "name": city,
            "count": 1,
            "language": "en",
            "format": "json"
        }

        geo_response = requests.get(
            geo_url,
            params=geo_params,
            timeout=15
        )

        geo_response.raise_for_status()

        geo_data = geo_response.json()

        if not geo_data.get("results"):
            return None

        location = geo_data["results"][0]

        latitude = location["latitude"]
        longitude = location["longitude"]

        # Get weather information

        weather_url = "https://api.open-meteo.com/v1/forecast"

        weather_params = {
            "latitude": latitude,
            "longitude": longitude,
            "current": (
                "temperature_2m,"
                "relative_humidity_2m,"
                "apparent_temperature,"
                "precipitation,"
                "weather_code,"
                "wind_speed_10m"
            ),
            "timezone": "auto"
        }

        weather_response = requests.get(
            weather_url,
            params=weather_params,
            timeout=15
        )

        weather_response.raise_for_status()

        weather_data = weather_response.json()

        return {
            "location": location,
            "weather": weather_data["current"]
        }

    except requests.RequestException as error:

        st.error(f"Weather service error: {error}")

        return None


# ==========================================
# 5. WEATHER DESCRIPTION
# ==========================================

def get_weather_description(code):

    descriptions = {
        0: "Clear Sky ☀️",
        1: "Mainly Clear 🌤️",
        2: "Partly Cloudy ⛅",
        3: "Overcast ☁️",
        45: "Foggy 🌫️",
        48: "Depositing Rime Fog 🌫️",
        51: "Light Drizzle 🌦️",
        53: "Moderate Drizzle 🌦️",
        55: "Dense Drizzle 🌧️",
        61: "Slight Rain 🌧️",
        63: "Moderate Rain 🌧️",
        65: "Heavy Rain 🌧️",
        71: "Slight Snowfall ❄️",
        73: "Moderate Snowfall ❄️",
        75: "Heavy Snowfall ❄️",
        80: "Rain Showers 🌦️",
        81: "Moderate Rain Showers 🌧️",
        82: "Heavy Rain Showers ⛈️",
        95: "Thunderstorm ⛈️",
        96: "Thunderstorm with Hail ⛈️",
        99: "Severe Thunderstorm ⛈️"
    }

    return descriptions.get(
        code,
        "Weather Information Unavailable"
    )


# ==========================================
# 6. HEADER
# ==========================================

st.title("✈️ AI Travel Assistant")

st.caption(
    "Explore destinations, calculate your travel budget "
    "and check current weather information."
)

st.divider()


# ==========================================
# 7. SIDEBAR
# ==========================================

with st.sidebar:

    st.title("🌍 Travel Preferences")

    destination = st.text_input(
        "Destination",
        placeholder="Example: Goa"
    )

    budget = st.selectbox(
        "Travel Budget",
        [
            "Not decided",
            "Budget-friendly",
            "₹5,000 - ₹10,000",
            "₹10,000 - ₹25,000",
            "₹25,000 - ₹50,000",
            "Above ₹50,000"
        ]
    )

    duration = st.selectbox(
        "Trip Duration",
        [
            "Not decided",
            "1-2 days",
            "3-5 days",
            "6-7 days",
            "1-2 weeks"
        ]
    )

    travelers = st.number_input(
        "Number of Travelers",
        min_value=1,
        max_value=20,
        value=1
    )

    if st.button("Clear Chat"):

        st.session_state.messages = []

        st.rerun()


# ==========================================
# 8. BUDGET CALCULATOR
# ==========================================

st.header("💰 Travel Budget Calculator")

st.write(
    "Enter your travel details to calculate "
    "your estimated trip expenses."
)

col1, col2 = st.columns(2)

with col1:

    budget_destination = st.text_input(
        "Enter Destination",
        value=destination,
        key="budget_destination"
    )

    number_of_people = st.number_input(
        "Number of People",
        min_value=1,
        max_value=20,
        value=int(travelers),
        key="budget_people"
    )

    days = st.number_input(
        "Number of Days",
        min_value=1,
        max_value=60,
        value=3
    )

    accommodation = st.number_input(
        "Accommodation per Room / Night (₹)",
        min_value=0,
        value=1500,
        step=500
    )

    rooms = st.number_input(
        "Number of Rooms",
        min_value=1,
        max_value=20,
        value=1
    )

with col2:

    food_per_person = st.number_input(
        "Food per Person / Day (₹)",
        min_value=0,
        value=500,
        step=100
    )

    transport_per_person = st.number_input(
        "Transport per Person (₹)",
        min_value=0,
        value=1000,
        step=500
    )

    activities_per_person = st.number_input(
        "Activities per Person (₹)",
        min_value=0,
        value=500,
        step=100
    )


if st.button("Calculate Budget", type="primary"):

    accommodation_cost = (
        accommodation * rooms * days
    )

    food_cost = (
        food_per_person * number_of_people * days
    )

    transport_cost = (
        transport_per_person * number_of_people
    )

    activities_cost = (
        activities_per_person * number_of_people
    )

    total_cost = (
        accommodation_cost
        + food_cost
        + transport_cost
        + activities_cost
    )

    st.subheader("📊 Budget Summary")

    st.metric(
        "Total Estimated Cost",
        f"₹{total_cost:,.0f}"
    )

    st.metric(
        "Cost Per Person",
        f"₹{total_cost / number_of_people:,.0f}"
    )

    st.markdown("### Expense Breakdown")

    st.write(f"🏨 Accommodation: ₹{accommodation_cost:,.0f}")
    st.write(f"🍽️ Food: ₹{food_cost:,.0f}")
    st.write(f"🚗 Transportation: ₹{transport_cost:,.0f}")
    st.write(f"🎟️ Activities: ₹{activities_cost:,.0f}")

    st.info(
        "These are estimated expenses based on your inputs. "
        "Actual costs may vary."
    )


# ==========================================
# 9. WEATHER INFORMATION
# ==========================================

st.divider()

st.header("🌤️ Weather Information")

st.write(
    "Check current weather conditions "
    "at your travel destination."
)

weather_city = st.text_input(
    "Enter City Name",
    value=destination,
    placeholder="Example: Hyderabad",
    key="weather_city"
)

if st.button("Check Weather", type="primary"):

    if not weather_city.strip():

        st.warning("Please enter a city name.")

    else:

        with st.spinner("Fetching weather information..."):

            result = get_weather(weather_city.strip())

        if result:

            location = result["location"]
            weather = result["weather"]

            st.subheader(
                f"📍 {location['name']}, "
                f"{location.get('country', '')}"
            )

            st.markdown(
                f"### {get_weather_description(weather['weather_code'])}"
            )

            weather_col1, weather_col2, weather_col3 = st.columns(3)

            weather_col1.metric(
                "Temperature",
                f"{weather['temperature_2m']} °C"
            )

            weather_col2.metric(
                "Feels Like",
                f"{weather['apparent_temperature']} °C"
            )

            weather_col3.metric(
                "Humidity",
                f"{weather['relative_humidity_2m']} %"
            )

            weather_col4, weather_col5 = st.columns(2)

            weather_col4.metric(
                "Wind Speed",
                f"{weather['wind_speed_10m']} km/h"
            )

            weather_col5.metric(
                "Precipitation",
                f"{weather['precipitation']} mm"
            )

            st.caption(
                f"Weather data time: {weather['time']}"
            )

        else:

            st.warning(
                "Weather information not found. "
                "Check the city name or try again."
            )


# ==========================================
# 10. AI TRAVEL CHATBOT
# ==========================================

st.divider()

st.header("💬 Chat with Travel Assistant")

# Display previous messages

for message in st.session_state.messages:

    with st.chat_message(message["role"]):

        st.markdown(message["content"])


# Get user input

user_input = st.chat_input(
    "Ask me about travel destinations..."
)


# Generate AI response

if user_input:

    st.session_state.messages.append(
        {
            "role": "user",
            "content": user_input
        }
    )

    with st.chat_message("user"):
        st.markdown(user_input)

    travel_context = f"""
    User Travel Preferences:

    Destination: {destination}
    Budget: {budget}
    Duration: {duration}
    Number of Travelers: {travelers}
    """

    conversation = [
        {
            "role": "system",
            "content": SYSTEM_PROMPT + "\n" + travel_context
        }
    ]

    conversation.extend(
        st.session_state.messages[-12:]
    )

    with st.chat_message("assistant"):

        try:

            with st.spinner("Planning your trip..."):

                response = client.chat.completions.create(
                    model="openai/gpt-oss-120b",
                    messages=conversation,
                    temperature=0.3,
                    max_tokens=1200
                )

                answer = response.choices[0].message.content

                if not answer:
                    raise ValueError("Empty response received.")

                st.markdown(answer)

                st.session_state.messages.append(
                    {
                        "role": "assistant",
                        "content": answer
                    }
                )

        except Exception as error:

            st.error(
                f"Unable to get a response: {error}"
            )

            st.session_state.messages.pop()
