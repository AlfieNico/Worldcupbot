import discord
import requests
import asyncio
import os
from dotenv import load_dotenv

load_dotenv()

DISCORD_TOKEN = os.getenv("DISCORD_TOKEN")
API_KEY = os.getenv("FOOTBALL_API_KEY")
CHANNEL_ID = int(os.getenv("CHANNEL_ID"))

intents = discord.Intents.default()
client = discord.Client(intents=intents)

API_URL = "https://api.football-data.org/v4/matches"

headers = {
    "X-Auth-Token": API_KEY
}

# store last known scores
last_scores = {}


# ---------------------------
# API CALL
# ---------------------------
def get_live_matches():
    response = requests.get(
        API_URL + "?status=LIVE",
        headers=headers
    )

    if response.status_code != 200:
        print("API error:", response.text)
        return []

    return response.json().get("matches", [])


# ---------------------------
# MAIN LOOP
# ---------------------------
async def match_loop():
    await client.wait_until_ready()
    channel = await client.fetch_channel(CHANNEL_ID)

    print("Match loop started...")

    while not client.is_closed():

        matches = get_live_matches()

        # only live/paused matches
        matches = [
            m for m in matches
            if m["status"] in ["IN_PLAY", "PAUSED"]
        ]

        for match in matches:
            match_id = match["id"]

            home = match["homeTeam"]["name"]
            away = match["awayTeam"]["name"]

            # safe score extraction
            score_home = match["score"]["fullTime"].get("home") or 0
            score_away = match["score"]["fullTime"].get("away") or 0

            score = (score_home, score_away)

            # first time seeing match
            if match_id not in last_scores:
                last_scores[match_id] = score
                continue

            # score changed → send update
            if last_scores[match_id] != score:
                last_scores[match_id] = score

                await channel.send(
                    f"⚽ LIVE UPDATE: {home} {score_home}-{score_away} {away}"
                )

        await asyncio.sleep(60)


# ---------------------------
# BOT READY EVENT
# ---------------------------
@client.event
async def on_ready():
    print(f"Logged in as {client.user}")
    client.loop.create_task(match_loop())


# ---------------------------
# RUN BOT
# ---------------------------
client.run(DISCORD_TOKEN)