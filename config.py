from pathlib import Path
from dotenv import load_dotenv
import os

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent
DATABASE_PATH = BASE_DIR / os.getenv("DATABASE_PATH", "data/cache/stock_research_agent.db")
MARKET_CACHE_TTL_HOURS = int(os.getenv("MARKET_CACHE_TTL_HOURS", "12"))
DEFAULT_INDEX_CODE = os.getenv("DEFAULT_INDEX_CODE", "000001")
DEFAULT_INDEX_NAME = os.getenv("DEFAULT_INDEX_NAME", "上证指数")
WATCHLIST_PATH = BASE_DIR / os.getenv("WATCHLIST_PATH", "config/watchlist.json")
USE_MOCK_NEWS = os.getenv("USE_MOCK_NEWS", "false").lower() == "true"
NEWS_CACHE_TTL_HOURS = int(os.getenv("NEWS_CACHE_TTL_HOURS", "6"))
NEWS_CACHE_DAYS = int(os.getenv("NEWS_CACHE_DAYS", "7"))
ANNOUNCEMENT_CACHE_DAYS = int(os.getenv("ANNOUNCEMENT_CACHE_DAYS", "30"))
USE_LLM = os.getenv("USE_LLM", "false").lower() == "true"
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "openai_compatible")
LLM_BASE_URL = os.getenv("LLM_BASE_URL", "")
LLM_API_KEY = os.getenv("LLM_API_KEY", "")
LLM_MODEL = os.getenv("LLM_MODEL", "")
