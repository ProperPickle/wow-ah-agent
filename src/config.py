import os

from dotenv import load_dotenv

load_dotenv()

# e.g. forever.pvp.horde.us: ruleset.faction.region
MARKET = os.getenv("MARKET", "forever.pvp.alliance.us")

# Optional. Free key = higher rate limit, longer allowed history ranges.
AHLEDGER_API_KEY = os.getenv("AHLEDGER_API_KEY", "")

# Risk limits (used from v1 onward; defined now so you see the shape)
BANKROLL_COPPER = int(os.getenv("BANKROLL_COPPER", "1000000"))  # 100g
MAX_BANKROLL_FRACTION_PER_ITEM = 0.20
HOUSE_CUT = 0.05          # faction auction house; neutral house (Booty Bay) is 0.15
MIN_SALES_PER_DAY = 1.0   # ignore items that barely move

# Neutral Auction House Settings
UMBRAL_REGION = os.getenv("UMBRAL_REGION", "us")
UMBRAL_RULESET = os.getenv("UMBRAL_RULESET", "pvp")
NEUTRAL_HOUSE_CUT = 0.15

# Settings
DETAILED = False

# Model Settings
MODEL_PROVIDER = os.getenv("MODEL_PROVIDER", "ollama")

# Ollama Settings
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen2.5:7b")

# OpenRouter Settings
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY", "")
OPENROUTER_MODEL = os.getenv(
    "OPENROUTER_MODEL",
    "google/gemini-4-hydrogen",
)