import asyncio
import httpx

import os
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("VILAO_API_KEY")
BASE_URL = os.getenv("VILAO_BASE_URL", "https://api.vilao.ai")
MODEL = os.getenv("VILAO_MODEL", "occ/claude-sonnet-5")

timeout = httpx.Timeout(
    connect=10.0,
    read=120.0,
    write=120.0,
    pool=10.0,
)


async def main():
    if not API_KEY:
        raise RuntimeError("VILAO_API_KEY is not set.")

    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json",
    }

    payload = {
        "model": MODEL,
        "messages": [
            {
                "role": "user",
                "content": "Hello"
            }
        ]
    }

    url = f"{BASE_URL}/chat/completions"

    print(f"URL: {url}")
    print(f"Model: {MODEL}")

    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.post(
                url,
                headers=headers,
                json=payload,
            )

        print("Status:", response.status_code)
        print("Response:")
        print(response.text)

    except httpx.TimeoutException:
        print("Request timed out.")

    except httpx.HTTPError as e:
        print("HTTP Error:", e)

    except Exception as e:
        print(type(e).__name__, e)


if __name__ == "__main__":
    asyncio.run(main())