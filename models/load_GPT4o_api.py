"""GPT-4o via OpenRouter, using the model ID from the repo's own loader (the paper states no snapshot) string
(confirmed live on OpenRouter's catalog as of 2026-11-09 -- unlike Qwen2.5-VL-7B
and Claude-3.5-Sonnet, this one wasn't deprecated). Same
call_model(image_path, prompt) -> (prog, prob) interface as the other loaders
in this directory, reads the key from OPENROUTER_API_KEY instead of the
paper's original hardcoded-empty-string pattern in models/load_GPT4o.py.
"""

import os
import base64
from mimetypes import guess_type
import time
import openai

client = openai.OpenAI(
    api_key=os.environ["OPENROUTER_API_KEY"],
    base_url="https://openrouter.ai/api/v1",
)

MODEL = "openai/gpt-4o-2024-11-20"


def local_image_to_data_url(image_path):
    mime_type, _ = guess_type(image_path)
    mime_type = mime_type or "application/octet-stream"
    with open(image_path, "rb") as f:
        encoded = base64.b64encode(f.read()).decode("utf-8")
    return f"data:{mime_type};base64,{encoded}"


def call_model(image_path, prompt, _retries=5):
    for attempt in range(_retries):
        try:
            response = client.chat.completions.create(
                model=MODEL,
                messages=[
                    {
                        "role": "system",
                        "content": "You are a helpful assistant that generates visual editing programs from image and instruction.",
                    },
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": prompt},
                            {
                                "type": "image_url",
                                "image_url": {
                                    "url": local_image_to_data_url(image_path)
                                },
                            },
                        ],
                    },
                ],
                temperature=0.7,
                max_tokens=512,
                top_p=0.5,
            )
            return response.choices[0].message.content.strip(), None
        except openai.RateLimitError as e:
            wait = 2 ** attempt * 5
            print(f"Rate limited (attempt {attempt + 1}/{_retries}), waiting {wait}s: {e}")
            time.sleep(wait)
        except Exception as e:
            print(f"Error calling model: {e}")
            return "None", None
    print(f"Error calling model: exhausted {_retries} retries on rate limiting")
    return "None", None
