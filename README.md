# Podcast Episode Assistant

A Python command-line tool that turns a podcast transcript into ready-to-publish show notes using Google's Gemini API.

Give it a transcript, and it generates:

- A short episode summary
- 5 episode title ideas
- 3–5 key takeaways
- Social media posts for X, LinkedIn and Instagram, each written for that platform's style

The results are printed and saved as a Markdown file, ready to paste into a podcast page.

**See a full example:** [examples/sample_episode_show_notes.md](examples/sample_episode_show_notes.md), generated from [samples/sample_episode.txt](samples/sample_episode.txt).

## How it works

```
transcript.txt ──► prompt + transcript ──► Gemini API ──► JSON reply ──► Markdown show notes
```

1. **Load** the transcript from a text file, with checks for missing or empty files.
2. **Prompt** Gemini with clear instructions, the exact JSON structure to return, and a rule to use only information from the transcript (to reduce made-up content).
3. **Parse** the structured JSON reply into a Python dictionary.
4. **Format** the results as Markdown and save them to `output/<transcript name>_show_notes.md`.

## Features

- **Structured output:** asks Gemini for JSON (`response_mime_type="application/json"`) so each part of the reply can be used reliably.
- **Retries with exponential backoff:** if the API is busy (503) or rate-limited (429), the tool waits 5, 10, then 20 seconds and tries again. Permanent errors, like an invalid key, stop right away with a clear message.
- **Safe API key handling:** the key is loaded from a `.env` file that is excluded from Git.
- **Works on any transcript:** pass a file path on the command line.

## Setup

Requires Python 3.9 or newer and a free Gemini API key from [Google AI Studio](https://aistudio.google.com).

```bash
git clone https://github.com/Cbasham3/podcast-episode-assistant.git
cd podcast-episode-assistant
python -m pip install -r requirements.txt
```

Create a file named `.env` in the project folder containing:

```
GEMINI_API_KEY=your_key_here
```

## Usage

Run it on the included sample transcript:

```bash
python episode_assistant.py
```

Or on your own transcript:

```bash
python episode_assistant.py path/to/your_transcript.txt
```

## Project structure

```
podcast-episode-assistant/
├── episode_assistant.py   # main program
├── requirements.txt       # Python libraries
├── samples/               # example transcript for testing
├── examples/              # example generated show notes
└── .gitignore             # keeps .env and generated output out of Git
```

## What I learned

- **Calling an LLM API from Python**, including authentication with an API key stored in environment variables.
- **Prompt engineering:** specifying the output format, length limits and platform style, and telling the model to stick to the source text. Small prompt changes noticeably changed the results.
- **Debugging real API errors:**
  - A `404 NOT_FOUND` error showed that the model I started with had been retired for new users. I read the error message, switched to a current model, and kept the model name in a single constant so future changes are a one-line fix.
  - Frequent `503 UNAVAILABLE` errors during busy periods led me to add retry logic with exponential backoff, which now recovers automatically.
- **Handling newer model responses:** the reply includes non-text "thinking" data, so the code reads only the text parts.
- **Keeping secrets out of version control** with `.env` and `.gitignore`.

## Ideas for future work

- A simple web interface with Streamlit
- Chapter markers with timestamps
- Transcribing audio files directly
- Splitting very long transcripts into chunks
