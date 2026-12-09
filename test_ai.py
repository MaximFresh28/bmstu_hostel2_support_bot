
import os
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

client = OpenAI(
    api_key=os.getenv("DEEPSEEK_API_KEY"),
    base_url="https://api.deepseek.com",
    timeout=12,
    max_retries=0
)

response = client.chat.completions.create(
    model=os.getenv("AI_MODEL"),
    messages=[
        {"role": "user", "content": "Привет! Ты работаешь?"}
    ],
    extra_body={"thinking": {"type": "disabled"}},
    max_tokens=200
)

print(response.choices[0].message.content)
print(response.usage)
