import os
from dotenv import load_dotenv

load_dotenv()


def _get_val(key: str, default: str = "") -> str:
    val = os.getenv(key)
    if val:
        return val
    try:
        import streamlit as st
        if hasattr(st, "secrets") and key in st.secrets:
            return str(st.secrets[key])
    except Exception:
        pass
    return default


DATABASE_URL = _get_val("DATABASE_URL")
print("DATABASE_URL LOADED =", DATABASE_URL)

TAVILY_API_KEY = _get_val("TAVILY_API_KEY", "")
AVIATION_STACK_API_KEY = _get_val("AVIATION_STACK_API_KEY", "")
OPENWEATHER_API_KEY = _get_val("OPENWEATHER_API_KEY", "")
GROQ_API_KEY = _get_val("GROQ_API_KEY", "")
GEMINI_API_KEY = _get_val("GEMINI_API_KEY") or _get_val("GOOGLE_API_KEY", "")

GOOGLE_CLIENT_ID = _get_val("GOOGLE_CLIENT_ID", "")
GOOGLE_CLIENT_SECRET = _get_val("GOOGLE_CLIENT_SECRET", "")
GOOGLE_REDIRECT_URI = _get_val("GOOGLE_REDIRECT_URI", "http://localhost:8501/")

SERPAPI_API_KEY = _get_val("SERPAPI_API_KEY", "")



# Auto-discover client_secret*.json if env variables are not set
if not GOOGLE_CLIENT_ID or not GOOGLE_CLIENT_SECRET:
    import glob
    import json
    secret_files = glob.glob(os.path.join(os.path.dirname(__file__), "client_secret*.json"))
    if secret_files:
        try:
            with open(secret_files[0], "r", encoding="utf-8") as f:
                data = json.load(f)
                client_info = data.get("web") or data.get("installed") or {}
                if not GOOGLE_CLIENT_ID:
                    GOOGLE_CLIENT_ID = client_info.get("client_id", "")
                if not GOOGLE_CLIENT_SECRET:
                    GOOGLE_CLIENT_SECRET = client_info.get("client_secret", "")
                if client_info.get("redirect_uris"):
                    GOOGLE_REDIRECT_URI = client_info["redirect_uris"][0]
        except Exception:
            pass


def get_llm(model_override: str = None):
    """
    Returns an instantiated LangChain Chat model.
    Prioritizes Groq if a Groq key is present, with automatic model sanitization.
    """
    # 1. Groq Integration
    if GROQ_API_KEY and GROQ_API_KEY.startswith("gsk_"):
        from langchain_groq import ChatGroq
        model_name = model_override or _get_val("GROQ_MODEL", "openai/gpt-oss-120b")

        # Sanitize any old/deprecated model names
        if "llama" in model_name.lower():
            model_name = "openai/gpt-oss-120b"

        return ChatGroq(
            model=model_name,
            groq_api_key=GROQ_API_KEY,
            temperature=0.3,
        )

    # 2. Google Gemini Integration
    gemini_key = GEMINI_API_KEY or (GROQ_API_KEY if GROQ_API_KEY.startswith(("AQ.", "AIza")) else "")
    if gemini_key:
        from langchain_google_genai import ChatGoogleGenerativeAI
        model_name = model_override or os.getenv("GEMINI_MODEL", "gemini-3.8-flash")
        if "2.5" in model_name:
            model_name = "gemini-3.8-flash"

        return ChatGoogleGenerativeAI(
            model=model_name,
            google_api_key=gemini_key,
            temperature=0.3,
        )

    # 3. Default fallback
    from langchain_groq import ChatGroq
    return ChatGroq(
        model="openai/gpt-oss-120b",
        groq_api_key=GROQ_API_KEY if GROQ_API_KEY else None,
    )
