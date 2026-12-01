# Reads a screenshot of the game board and extracts the 9 players on it
# using Claude's vision API. Used by app.py's "Read board from a screenshot"
# section.
#
# Everything needed to build a Player comes straight off the card — name,
# team, position, draft year, rarity — rather than looking the player up in
# players_db.json. The game's card names are its own thing and don't match
# real NFL names (nicknames, made-up characters, etc.), so a database lookup
# was never going to reliably match them. Division is still derived in code
# from the fixed TEAM_TO_DIVISION mapping in models.py, not asked of the model.
#
# Deliberately doesn't ask which *slot* each player is in — solver.solve()
# figures out placement on its own (see the "auto-optimize only" note at the
# top of app.py).

import base64
import json
import re

from anthropic import Anthropic

from models import TEAM_TO_DIVISION

VISION_MODEL = "claude-sonnet-5"

VALID_TEAMS = ", ".join(sorted(TEAM_TO_DIVISION.keys()))

PROMPT = f"""This is a screenshot from a mobile football lineup-building game called Griddy. It shows a board of player cards.

For each player card visible on the board, identify:
- "name": the player's name exactly as shown on the card, even if it's a made-up character and doesn't match a real NFL player
- "team": the player's NFL team, as one of these exact abbreviations: {VALID_TEAMS}
- "position": one of QB, RB, WR, TE based on the position shown on the card
- "draft": the draft year shown on the card, as a 4-digit number
- "rarity": one of Bronze, Silver, Gold, Platinum, Hero based on the card's color/border/rarity badge

There should be exactly 9 player cards. Respond with ONLY a JSON array of objects with keys "name", "team", "position", "draft", "rarity" — no other text, no markdown formatting, no code fences."""


def _extract_json(text):
    # The model sometimes wraps its answer in a ```json fence despite being
    # asked not to — strip that before parsing rather than failing on it.
    text = text.strip()
    match = re.search(r"```(?:json)?\s*(.*?)```", text, re.DOTALL)
    if match:
        text = match.group(1).strip()
    return json.loads(text)


def read_board_image(image_bytes, media_type, api_key):
    client = Anthropic(api_key=api_key)
    b64 = base64.standard_b64encode(image_bytes).decode("utf-8")
    response = client.messages.create(
        model=VISION_MODEL,
        max_tokens=1024,
        messages=[{
            "role": "user",
            "content": [
                {"type": "image", "source": {"type": "base64", "media_type": media_type, "data": b64}},
                {"type": "text", "text": PROMPT},
            ],
        }],
    )
    text = next(block.text for block in response.content if block.type == "text")
    return _extract_json(text)
