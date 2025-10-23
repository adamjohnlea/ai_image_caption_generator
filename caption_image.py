#!/usr/bin/env python3
"""
AI Image Captioner

A minimal CLI that takes an image file path, encodes the image, and uses an OpenAI
vision-capable model to describe what's in the image in one or two sentences.

Usage:
  python caption_image.py /path/to/image.jpg [--model gpt-4o-mini] [--max-tokens 100]

Requirements:
  - Python 3.9+
  - openai Python package (>=1.0.0)
  - Environment variable OPENAI_API_KEY set to your API key

Notes:
  - The script reads the image, detects its MIME type, and sends it as a data URL
    to the OpenAI API using a multimodal chat completion.
  - Defaults to model "gpt-4o-mini" which supports vision.
"""
from __future__ import annotations

import argparse
import base64
import mimetypes
import os
import sys
from typing import Optional

try:
    from openai import OpenAI
except Exception:  # pragma: no cover - import-time guidance only
    OpenAI = None  # type: ignore


DEFAULT_MODEL = "gpt-4o-mini"


def infer_mime_type(path: str) -> str:
    mime, _ = mimetypes.guess_type(path)
    # Fallback to octet-stream if unknown, though most image types should be detected
    return mime or "application/octet-stream"


def encode_image_to_data_url(path: str) -> str:
    if not os.path.isfile(path):
        raise FileNotFoundError(f"Image file not found: {path}")
    mime = infer_mime_type(path)
    with open(path, "rb") as f:
        data = f.read()
    b64 = base64.b64encode(data).decode("utf-8")
    return f"data:{mime};base64,{b64}"


def build_prompt() -> str:
    return (
        "You are an assistant that writes concise, vivid captions for images. "
        "Describe what is in the image in one or two sentences. Avoid speculative details."
    )


def caption_image(
    image_path: str,
    model: str = DEFAULT_MODEL,
    max_tokens: int = 100,
    api_key: Optional[str] = None,
) -> str:
    """Generate a caption for an image using OpenAI's vision model.

    Args:
        image_path: Path to the image file.
        model: Vision-capable model to use (default: gpt-4o-mini).
        max_tokens: Max tokens for the response.
        api_key: Optional API key override. If None, reads OPENAI_API_KEY.

    Returns:
        The caption text.
    """
    if OpenAI is None:
        raise RuntimeError(
            "The 'openai' package is required. Install with: pip install openai"
        )

    api_key = api_key or os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise EnvironmentError(
            "OPENAI_API_KEY environment variable is not set."
        )

    data_url = encode_image_to_data_url(image_path)

    client = OpenAI(api_key=api_key)

    # Use chat.completions with image_url content for multimodal input
    # This format is supported by vision-capable models such as gpt-4o and gpt-4o-mini.
    prompt_text = build_prompt()

    try:
        resp = client.chat.completions.create(
            model=model,
            messages=[
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt_text},
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": data_url,
                            },
                        },
                    ],
                }
            ],
            temperature=0.4,
            max_tokens=max_tokens,
        )
    except Exception as e:  # surface helpful error details
        raise RuntimeError(f"OpenAI API call failed: {e}") from e

    message = resp.choices[0].message if resp and resp.choices else None
    if not message or not getattr(message, "content", None):
        raise RuntimeError("Empty response from OpenAI API")

    return message.content.strip()


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="AI Image Captioner (OpenAI Vision)")
    parser.add_argument("image_path", help="Path to the image file")
    parser.add_argument(
        "--model",
        default=DEFAULT_MODEL,
        help=f"OpenAI vision model to use (default: {DEFAULT_MODEL})",
    )
    parser.add_argument(
        "--max-tokens",
        type=int,
        default=100,
        help="Maximum tokens for the response (default: 100)",
    )
    return parser.parse_args(argv)


def main(argv: Optional[list[str]] = None) -> int:
    args = parse_args(argv or sys.argv[1:])
    try:
        caption = caption_image(
            image_path=args.image_path,
            model=args.model,
            max_tokens=args.max_tokens,
        )
        print(caption)
        return 0
    except FileNotFoundError as e:
        print(f"Error: {e}", file=sys.stderr)
    except EnvironmentError as e:
        print(f"Error: {e}", file=sys.stderr)
    except RuntimeError as e:
        print(f"Error: {e}", file=sys.stderr)
    except Exception as e:
        print(f"Unexpected error: {e}", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
