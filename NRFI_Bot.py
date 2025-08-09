import discord
from discord.ext import commands
import requests
from bs4 import BeautifulSoup

from dotenv import load_dotenv
import os
from pathlib import Path    # optional, helps locate .env reliably

# load .env from the script directory (robust)
env_path = Path(__file__).parent / ".env"
load_dotenv(dotenv_path=env_path)

TOKEN = os.getenv("DISCORD_BOT_TOKEN")

# safety check so script fails early with a helpful message
if not TOKEN:
    raise SystemExit("ERROR: DISCORD_TOKEN not found. Create a .env file with DISCORD_TOKEN=your_token")

intents = discord.Intents.default()
intents.message_content = True  # Needed to read message content for commands

bot = commands.Bot(command_prefix="!", intents=intents)

MAX_DISCORD_MESSAGE_LENGTH = 1900  # To avoid hitting Discord's 2000 char limit

def chunk_message(message, max_length=MAX_DISCORD_MESSAGE_LENGTH):
    """Split message into chunks <= max_length, breaking at newlines."""
    lines = message.split('\n')
    chunks = []
    current_chunk = ""
    for line in lines:
        if len(current_chunk) + len(line) + 1 > max_length:
            chunks.append(current_chunk)
            current_chunk = ""
        current_chunk += line + "\n"
    if current_chunk:
        chunks.append(current_chunk)
    return chunks

@bot.command(name='nrfi')
async def fetch_nrfi(ctx):
    url = "https://thecrowdsline.ai/mlb/stats/pitchers?season=2025&startingToday=true"

    try:
        response = requests.get(url)
        response.raise_for_status()
    except Exception as e:
        await ctx.send(f"Failed to fetch data: {e}")
        return

    soup = BeautifulSoup(response.text, "html.parser")
    table = soup.find("table")

    if not table:
        await ctx.send("Stats table not found on the page.")
        return

    rows = table.find_all("tr")

    results = []
    results.append("**NRFI % and Streaks for MLB Pitchers (2025 Starting Today)**")
    results.append("Format: Name - Record | NRFI% | Streak")
    results.append("")

    for row in rows[1:]:  # Skip header row
        cols = row.find_all("td")
        if len(cols) != 13:
            continue

        rank = cols[0].text.strip()
        raw_name = cols[1].text.strip()
        record = ""
        if "(" in raw_name and ")" in raw_name:
            record = raw_name[raw_name.find("("): raw_name.find(")")+1]
        name_part = raw_name.replace(record, "").strip()
        half_len = len(name_part) // 2
        if name_part[:half_len] == name_part[half_len:]:
            name = name_part[:half_len].strip()
        else:
            name = name_part

        # SWAPPED HERE: NRFI % from col[2], streak from col[3]
        nrfi_percent = cols[2].text.strip()
        if " " in nrfi_percent:
            nrfi_percent = nrfi_percent.split()[0]
        streak = cols[3].text.strip()

        line = f"{rank}. {name} {record} | NRFI%: {nrfi_percent}% | Streak: {streak}"
        results.append(line)

    message = "\n".join(results)
    chunks = chunk_message(message)

    for chunk in chunks:
        await ctx.send(chunk)

bot.run(TOKEN)
