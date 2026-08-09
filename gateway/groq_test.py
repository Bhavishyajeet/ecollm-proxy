import os
from dotenv import load_dotenv
from groq import Groq

load_dotenv()  # reads the .env file and loads GROQ_API_KEY into the environment

client = Groq(api_key=os.getenv("GROQ_API_KEY"))

response = client.chat.completions.create(
    model="llama-3.1-8b-instant",
    messages=[
        {"role": "user", "content": "What is the capital of France?"}
    ],
    temperature=0.3,
)

print("Response:", response.choices[0].message.content)
print("Prompt tokens used:", response.usage.prompt_tokens)
print("Completion tokens used:", response.usage.completion_tokens)