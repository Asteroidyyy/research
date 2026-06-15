from pathlib import Path
from dotenv import load_dotenv
import os

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent
DATABASE_PATH = BASE_DIR / os.getenv("DATABASE_PATH", "data/cache/stock_research_agent.db")
MARKET_CACHE_TTL_HOURS = int(os.getenv("MARKET_CACHE_TTL_HOURS", "12"))
DEFAULT_INDEX_CODE = os.getenv("DEFAULT_INDEX_CODE", "000001")

