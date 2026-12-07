"""Gemini-2.5-Pro via OpenRouter, using the model ID from the repo's own loader (the paper states no snapshot)
string ("gemini-2.5-pro", confirmed live on OpenRouter's catalog as of
2026-11-09). Same call_model(image_path, prompt) -> (prog, prob) interface as
the other loaders in this directory, reads the key from OPENROUTER_API_KEY.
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

MODEL = "google/gemini-2.5-pro"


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
                # Gemini-2.5-Pro is a thinking/reasoning model -- a real test
                # call showed reasoning_tokens=473 of a 512 max_tokens budget,
                # leaving almost nothing for visible content (and empty
                # content on 16/100 samples in the first run). Raised budget
                # + capped reasoning effort low so more goes to the plan text.
                max_tokens=2048,
                top_p=0.5,
                extra_body={"reasoning": {"effort": "low"}},
            )
            content = response.choices[0].message.content
            if not content:
                raise ValueError(
                    f"message.content is empty/None (finish_reason={response.choices[0].finish_reason!r}) -- reasoning likely consumed the token budget"
                )
            return content.strip(), None
        except openai.RateLimitError as e:
            wait = 2 ** attempt * 5
            print(f"Rate limited (attempt {attempt + 1}/{_retries}), waiting {wait}s: {e}")
            time.sleep(wait)
        except ValueError as e:
            print(f"Empty content (attempt {attempt + 1}/{_retries}), retrying: {e}")
        except Exception as e:
            print(f"Error calling model: {e}")
            return "None", None
    print(f"Error calling model: exhausted {_retries} retries")
    return "None", None
