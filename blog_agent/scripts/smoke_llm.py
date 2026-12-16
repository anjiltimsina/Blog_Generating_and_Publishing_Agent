"""Try a provider and model by hand: python -m scripts.smoke_llm gemini gemini-3.6-flash
Reads the key from the AI_KEY environment variable so it never lands in shell history."""
import os
import sys

from pydantic import BaseModel

from app.llm.context import AIConfig, use_ai
from app.llm.factory import ModelRole, get_llm, get_structured_llm


class Greeting(BaseModel):
    message: str


provider, model = sys.argv[1], sys.argv[2]
with use_ai(AIConfig(provider, model, os.environ["AI_KEY"])):
    for role in ModelRole:
        print(f"--- {role.value} ---")
        print(get_llm(role).invoke("Reply with one word: hello").text)
    print("--- structured (strong) ---")
    print(get_structured_llm(ModelRole.strong, Greeting).invoke("Say hi in a short message"))