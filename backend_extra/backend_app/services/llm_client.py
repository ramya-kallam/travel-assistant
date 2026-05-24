# import os
# import google.generativeai as genai

# genai.configure(api_key=os.getenv("GEMINI_API_KEY"))

# model = genai.GenerativeModel("models/gemini-1.5-flash")

# def call_gemini(prompt: str) -> str:
#     response = model.generate_content(prompt)
#     return response.text

from google import genai
import os
import itertools
# pyrefly: ignore [missing-import]
from langchain_mistralai import ChatMistralAI
from tenacity import retry, wait_exponential, stop_after_attempt, retry_if_exception_type

print("Initializing Mistral client with Key Rotation")

# Multiple API keys to distribute the load and avoid rate limits
API_KEYS_ENV = os.environ.get("MISTRAL_API_KEYS", "")
if API_KEYS_ENV:
    API_KEYS = [k.strip() for k in API_KEYS_ENV.split(",") if k.strip()]
else:
    API_KEYS = [""]

# Iterator to rotate keys endlessly in round-robin fashion
key_cycle = itertools.cycle(API_KEYS)

def get_next_llm():
    """Returns a new ChatMistralAI instance using the next API key in the rotation."""
    next_key = next(key_cycle)
    return ChatMistralAI(model="mistral-large-latest", mistral_api_key=next_key)

def get_next_llm_small():
    """Returns a new ChatMistralAI instance using Mistral Small."""
    next_key = next(key_cycle)
    return ChatMistralAI(model="mistral-small-latest", mistral_api_key=next_key)

# Global LLM instance, will be swapped out when a rate limit is hit
current_llm = get_next_llm()
current_llm_small = get_next_llm_small()

def is_rate_limit(exception):
    """Check if the exception is a rate limit error (429)."""
    if isinstance(exception, Exception):
         if "429" in str(exception) or "Rate limit" in str(exception) or "quota" in str(exception).lower():
              return True
    return False

@retry(
    wait=wait_exponential(multiplier=1.5, min=1, max=10),
    stop=stop_after_attempt(6),
    retry=retry_if_exception_type(Exception),
    before_sleep=lambda retry_state: print(f"⚠️ Rate limit hit. Rotating key and retrying in {retry_state.next_action.sleep:.1f}s... (Attempt {retry_state.attempt_number})") if is_rate_limit(retry_state.outcome.exception()) else None
)
def call_gemini(prompt: str) -> str:
    global current_llm
    try:
        response = current_llm.invoke(prompt)
        return response.content
    except Exception as e:
        if is_rate_limit(e):
            print("Swapping Mistral API Key due to rate limits...")
            current_llm = get_next_llm()  # 🔄 Rotate key immediately
            raise e # Reraise to trigger tenacity retry
        print(f"Non-ratelimit error in call_gemini: {e}")
        return "{}" # Return empty JSON if it's some other weird error

@retry(
    wait=wait_exponential(multiplier=1.5, min=1, max=10),
    stop=stop_after_attempt(6),
    retry=retry_if_exception_type(Exception),
    before_sleep=lambda retry_state: print(f"⚠️ Rate limit hit. Rotating key and retrying in {retry_state.next_action.sleep:.1f}s... (Attempt {retry_state.attempt_number})") if is_rate_limit(retry_state.outcome.exception()) else None
)
def call_mistral_small(prompt: str) -> str:
    global current_llm_small
    try:
        response = current_llm_small.invoke(prompt)
        return response.content
    except Exception as e:
        if is_rate_limit(e):
            print("Swapping Mistral API Key due to rate limits (Small)...")
            current_llm_small = get_next_llm_small()
            raise e
        print(f"Non-ratelimit error in call_mistral_small: {e}")
        return "{}"



import json
import re

def extract_json_from_llm(text: str) -> dict:
    """
    Extracts JSON object from LLM response that may contain
    markdown fences or extra text.
    """

    # Case 1: ```json ... ```
    match = re.search(r"```json\s*(\{.*?\})\s*```", text, re.DOTALL)
    if match:
        return json.loads(match.group(1), strict=False)

    # Case 2: ``` ... ```
    match = re.search(r"```\s*(\{.*?\})\s*```", text, re.DOTALL)
    if match:
        return json.loads(match.group(1), strict=False)

    # Case 3: Raw JSON
    return json.loads(text, strict=False)
