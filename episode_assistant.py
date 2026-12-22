"""
Podcast Episode Assistant (Step 3)

Turns a podcast transcript into a summary, title ideas, key points and
social media posts, then saves everything as a Markdown show notes file.

How to run (from the podcast-assistant folder):
    python episode_assistant.py
    python episode_assistant.py samples/sample_episode.txt   (or any other transcript)
"""

import json
import os
import sys
import time

from dotenv import load_dotenv
from google import genai
from google.genai import types

# Change this one line if Google retires the model.
MODEL = "gemini-3.5-flash-lite"

DEFAULT_TRANSCRIPT = os.path.join("samples", "sample_episode.txt")
OUTPUT_FOLDER = "output"

# The prompt: clear instructions + the exact JSON shape we want back.
PROMPT_TEMPLATE = """You are an assistant that helps podcast creators publish episodes.

Read the podcast transcript below and return JSON with exactly these keys:
- "summary": a 2-3 sentence summary of the episode for listeners.
- "titles": a list of 5 catchy episode title ideas, each under 60 characters.
- "key_points": a list of 3-5 main takeaways, one short sentence each.
- "social_posts": an object with three keys:
    - "x": a post for X (Twitter), under 280 characters, with 1-2 hashtags.
    - "linkedin": a professional LinkedIn post of 3-5 sentences that ends with a question to the reader.
    - "instagram": a friendly Instagram caption with a few emojis and 3-5 hashtags at the end.

Only use information that is in the transcript. Do not invent guests, facts or links.

TRANSCRIPT:
{transcript}
"""


def load_transcript(path):
    """Read the transcript file and return its text."""
    if not os.path.exists(path):
        sys.exit(f"Transcript not found: {path}")
    with open(path, "r", encoding="utf-8") as f:
        text = f.read().strip()
    if not text:
        sys.exit(f"Transcript is empty: {path}")
    return text


def call_with_retries(client, prompt, config, max_attempts=4):
    """Call Gemini, retrying if the server is busy (503) or rate-limited (429).

    Waits 5, 10, then 20 seconds between attempts ("exponential backoff").
    Other errors, like a bad API key, stop the program right away.
    """
    wait_seconds = 5
    for attempt in range(1, max_attempts + 1):
        try:
            return client.models.generate_content(model=MODEL, contents=prompt, config=config)
        except Exception as err:
            message = str(err)
            temporary = "503" in message or "429" in message
            if not temporary or attempt == max_attempts:
                sys.exit(f"API call failed: {err}")
            print(f"Gemini is busy (attempt {attempt} of {max_attempts}). "
                  f"Retrying in {wait_seconds} seconds...")
            time.sleep(wait_seconds)
            wait_seconds *= 2


def get_response_text(response):
    """Join only the text parts of the reply.

    Newer Gemini models also send hidden "thinking" data (thought_signature).
    Reading the text parts ourselves avoids the warning that response.text prints.
    """
    try:
        parts = response.candidates[0].content.parts
    except (AttributeError, IndexError, TypeError):
        sys.exit("Gemini returned an empty reply. Try running the script again.")
    return "".join(part.text for part in parts if getattr(part, "text", None))


def generate_episode_info(client, transcript):
    """Send the transcript to Gemini and return the parsed JSON as a dictionary."""
    prompt = PROMPT_TEMPLATE.format(transcript=transcript)

    # response_mime_type tells Gemini to reply with JSON only (no extra text).
    config = types.GenerateContentConfig(response_mime_type="application/json")

    response = call_with_retries(client, prompt, config)
    text = get_response_text(response)

    try:
        return json.loads(text)
    except json.JSONDecodeError:
        sys.exit("The model did not return valid JSON. Raw reply:\n" + text)


def build_markdown(info, source_name):
    """Turn the results dictionary into Markdown show notes text."""
    titles = info.get("titles", [])
    posts = info.get("social_posts", {})

    lines = []
    lines.append(f"# {titles[0] if titles else 'Episode Show Notes'}")
    lines.append("")
    lines.append(f"*Generated from `{source_name}` with {MODEL}.*")
    lines.append("")

    lines.append("## Summary")
    lines.append(info.get("summary", "(missing)"))
    lines.append("")

    lines.append("## Title Ideas")
    for number, title in enumerate(titles, start=1):
        lines.append(f"{number}. {title}")
    lines.append("")

    lines.append("## Key Points")
    for point in info.get("key_points", []):
        lines.append(f"- {point}")
    lines.append("")

    lines.append("## Social Media Posts")
    for label, key in [("X (Twitter)", "x"), ("LinkedIn", "linkedin"), ("Instagram", "instagram")]:
        lines.append(f"### {label}")
        lines.append(posts.get(key, "(missing)"))
        lines.append("")

    return "\n".join(lines)


def save_markdown(markdown, transcript_path):
    """Save the show notes in the output folder and return the file path."""
    os.makedirs(OUTPUT_FOLDER, exist_ok=True)  # creates the folder if it doesn't exist
    base_name = os.path.splitext(os.path.basename(transcript_path))[0]
    output_path = os.path.join(OUTPUT_FOLDER, f"{base_name}_show_notes.md")
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(markdown)
    return output_path


def main():
    load_dotenv()
    if not os.getenv("GEMINI_API_KEY"):
        sys.exit("No API key found. Create a .env file with GEMINI_API_KEY=your_key_here")

    # Use the file given on the command line, or the sample transcript.
    path = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_TRANSCRIPT
    transcript = load_transcript(path)
    print(f"Read {len(transcript)} characters from {path}. Asking Gemini...")

    client = genai.Client()
    info = generate_episode_info(client, transcript)

    markdown = build_markdown(info, os.path.basename(path))
    print("\n" + markdown)

    output_path = save_markdown(markdown, path)
    print(f"Saved show notes to {output_path}")


if __name__ == "__main__":
    main()
