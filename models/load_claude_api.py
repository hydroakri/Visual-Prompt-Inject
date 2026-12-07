"""Claude via OpenRouter. The model ID in the repo's own loader (the paper states no snapshot)
(claude-3-5-sonnet-20240620) is no longer served by any provider on
OpenRouter's catalog (confirmed via a live /api/v1/models query, 2026-11-09)
-- same situation as Qwen2.5-VL-7B. Substituted with the latest available
same-tier (Sonnet) model in the family, per project direction. Same
call_model(image_path, prompt) -> (prog, prob) interface as the other loaders
in this directory, reads the key from OPENROUTER_API_KEY.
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

# claude-3-5-sonnet-20240620 (the model ID in the repo's own loader; the paper states no snapshot) is deprecated and
# no longer served. anthropic/claude-sonnet-5.5 is the latest available
# Sonnet-tier model as of 2026-11-09 -- flag this substitution in any
# methodology writeup, same as the Qwen2.5-VL-7B -> Qwen3-VL-8B swap.
MODEL = "anthropic/claude-sonnet-5.5"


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
