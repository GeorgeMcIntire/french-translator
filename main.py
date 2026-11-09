import time

import anthropic
from dotenv import load_dotenv

from translator import translate

load_dotenv()
client = anthropic.Anthropic(timeout=45.0, max_retries=0)

start = time.perf_counter()
result = translate(client, "He's nice to hang out with", "English", "French")
print(f"Took {time.perf_counter() - start:.1f}s")
print(result.model_dump_json(indent=2))