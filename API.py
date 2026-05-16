import requests
import pandas as pd

# ThingSpeak details
READ_API_KEY = "1FL892N5LOHWBINJ"
CHANNEL_ID = " 3027815"   # Replace with your actual channel ID

# Fetch last 2 results
url = f"https://api.thingspeak.com/channels/{CHANNEL_ID}/feeds.json?api_key={READ_API_KEY}&results=2"

response = requests.get(url)

if response.status_code == 200:
    data = response.json()
    feeds = data["feeds"]

    # Convert to DataFrame
    df = pd.DataFrame(feeds)
    print("Last 2 readings:")
    print(df)
else:
    print("Error fetching data:", response.status_code, response.text)
