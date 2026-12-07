"""Qwen2.5-VL-7B-Instruct via OpenRouter, as a precision-matched alternative to
the local GGUF/bitsandbytes loaders (both blocked on this 6GB GPU -- see
docs/progress/2026-11-05-qwen7b-quantization-comparison.md). Same
call_model(image_path, prompt) -> (prog, prob) interface as models/load_GPT4o.py,
so it plugs into the existing lvlm_to_module dicts unchanged.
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

# qwen2.5-vl-7b-instruct (the model named in the paper; the paper states no snapshot) was pulled from
# OpenRouter's catalog -- no provider serves it anymore (confirmed via a
# live API call, 404). qwen3-vl-8b-instruct is the closest same-family,
# closest-size replacement currently served. This is a newer generation
# (Qwen3 vs Qwen2.5), not an exact version match -- flag this substitution
# explicitly in any methodology writeup.
MODEL = "qwen/qwen3-vl-8b-instruct"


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
