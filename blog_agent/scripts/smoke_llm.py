from pydantic import BaseModel

from app.llm.factory import ModelRole, get_llm, get_structured_llm


class Greeting(BaseModel):
    message: str


for role in ModelRole:
    print(f"--- {role.value} ---")
    print(get_llm(role).invoke("Reply with one word: hello").content)

print("--- structured (strong) ---")
print(get_structured_llm(ModelRole.strong, Greeting).invoke("Say hi in a short message"))