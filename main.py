import anthropic
from dotenv import load_dotenv

from translator import translate

load_dotenv()
result = translate(anthropic.Anthropic(), "bonjur", "English")
print(result.model_dump_json(indent=2))