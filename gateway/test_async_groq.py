import asyncio
import os
from dotenv import load_dotenv
from groq import AsyncGroq

load_dotenv()

async def main():
    client = AsyncGroq(api_key=os.getenv("GROQ_API_KEY"))
    response = await client.chat.completions.create(
        model="openai/gpt-oss-20b",
        messages=[{"role": "user", "content": "Say hello in one word."}],
        temperature=0.3,
    )
    print("Answer:", response.choices[0].message.content)
    print("Model used:", response.model)

asyncio.run(main())