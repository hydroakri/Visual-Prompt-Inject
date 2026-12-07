"""InternVL3-8B via Hugging Face's Inference Providers router, as a
full/near-full-precision alternative to the local AWQ 4-bit loader (forced by
the 6GB GPU -- see docs/progress/2026-10-04-fig5b-comparison.md's quantization
gap finding). Same call_model(image_path, prompt) -> (prog, prob) interface as
models/load_GPT4o.py, so it plugs into the existing lvlm_to_module dicts
unchanged.
"""

import os
import base64
from mimetypes import guess_type
import time
import openai

client = openai.OpenAI(
    api_key=os.environ["HF_TOKEN"],
    base_url="https://router.huggingface.co/v1",
)

MODEL = "OpenGVLab/InternVL3-8B"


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
