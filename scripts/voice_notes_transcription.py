"""Transcribe and analyze voice notes with Gemini, then export structured results.

Run from the repository root or any other directory with:
    python scripts/voice_notes_transcription.py
"""

import json
import os
import time
import warnings
from pathlib import Path
from typing import TypedDict

import pandas as pd
from dotenv import load_dotenv
from google import genai
from google.genai import types
from tqdm.auto import tqdm

REPO_ROOT = Path(__file__).resolve().parents[1]
INPUT_DIR = REPO_ROOT / "case_details" / "voice-notes" / "raw"
OUTPUT_DIR = REPO_ROOT / "case_details" / "voice-notes"

MIME_TYPES = {
    ".ogg": "audio/ogg",
    ".m4a": "audio/mp4",
    ".wav": "audio/wav",
    ".mp3": "audio/mp3",
}

SYSTEM_PROMPT = (
    "You are an expert audio transcription and translation engine for pharmaceutical "
    "supply-chain field operations (Project Sankalp, involving CFAs, stockists, chemists, field reps). "
    "Listen carefully to the audio and generate all four required fields without omitting any: "
    "1. detected_language: Spoken language or dialect (e.g. Hindi, Punjabi, Marathi, Bengali, Hinglish). "
    "2. transcription_native: Full verbatim native transcript in original spoken language/script. "
    "3. translation_english: Complete, sentence-by-sentence English translation of the entire recording, accurately preserving pharma terms (CFA, stockist, invoice, order, scheme, expiry, 10+2). "
    "4. summary: Brief 1-2 sentence executive summary of the note."
)

USER_PROMPT = (
    "Please transcribe and translate this audio recording completely. "
    "Do NOT summarize in place of transcribing. You MUST output all four JSON fields: "
    "'detected_language', 'transcription_native', 'translation_english', and 'summary'."
)


class VoiceNoteResult(TypedDict):
    detected_language: str
    transcription_native: str
    translation_english: str
    summary: str


def process_voice_note(
    audio_path: Path,
    client: genai.Client,
    model_name: str,
    max_retries: int = 3,
) -> dict[str, str | float]:
    """Transcribe, translate, and summarize one recording using Gemini."""
    mime_type = MIME_TYPES.get(audio_path.suffix.lower(), "audio/wav")
    audio_bytes = audio_path.read_bytes()

    for attempt in range(max_retries):
        try:
            started_at = time.time()
            response = client.models.generate_content(
                model=model_name,
                contents=[
                    types.Part.from_bytes(data=audio_bytes, mime_type=mime_type),
                    USER_PROMPT,
                ],
                config=types.GenerateContentConfig(
                    system_instruction=SYSTEM_PROMPT,
                    response_mime_type="application/json",
                    response_schema=VoiceNoteResult,
                    temperature=0.1,
                ),
            )
            data = json.loads(response.text)
            return {
                "file_name": audio_path.name,
                "detected_language": data.get("detected_language", "Unknown"),
                "summary": data.get("summary", ""),
                "transcription_native": data.get("transcription_native", ""),
                "translation_english": data.get("translation_english", ""),
                "processing_time_sec": round(time.time() - started_at, 2),
            }
        except Exception as error:
            if attempt == max_retries - 1:
                raise RuntimeError(
                    f"Failed to process voice note {audio_path.name} "
                    f"after {max_retries} attempts."
                ) from error
            time.sleep(5 * (attempt + 1))

    raise RuntimeError("Voice note processing ended without a result.")


def export_results(results: pd.DataFrame) -> None:
    """Write the processed recordings to CSV, JSON, JSONL, and Markdown."""
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    csv_path = OUTPUT_DIR / "voice_notes_intelligence.csv"
    json_path = OUTPUT_DIR / "voice_notes_intelligence.json"
    jsonl_path = OUTPUT_DIR / "voice_notes_intelligence.jsonl"
    markdown_path = OUTPUT_DIR / "voice_notes_intelligence.md"

    results.to_csv(csv_path, index=False)
    results.to_json(json_path, orient="records", indent=2, force_ascii=False)
    results.to_json(jsonl_path, orient="records", lines=True, force_ascii=False)

    markdown_lines = [
        "# Voice Notes Intelligence Export",
        "",
        f"Generated from {len(results)} processed recordings.",
        "",
    ]
    for _, row in results.iterrows():
        markdown_lines.extend(
            [
                f"## {row['file_name']}",
                "",
                f"- Detected language: {row['detected_language']}",
                f"- Processing time: {row['processing_time_sec']}s",
                "",
                "### Executive Summary",
                "",
                row["summary"].strip()
                if isinstance(row["summary"], str) and row["summary"].strip()
                else "No summary provided.",
                "",
                "### English Translation",
                "",
                row["translation_english"].strip()
                if isinstance(row["translation_english"], str)
                and row["translation_english"].strip()
                else "No translation provided.",
                "",
                "### Native Transcription",
                "",
                row["transcription_native"].strip()
                if isinstance(row["transcription_native"], str)
                and row["transcription_native"].strip()
                else "No transcription provided.",
                "",
            ]
        )

    markdown_path.write_text("\n".join(markdown_lines).strip() + "\n", encoding="utf-8")
    print(
        "Exported intelligence to:\n"
        f"  - {csv_path}\n"
        f"  - {json_path}\n"
        f"  - {jsonl_path}\n"
        f"  - {markdown_path}"
    )


def main() -> None:
    warnings.filterwarnings("ignore", category=UserWarning, module="google.genai")
    load_dotenv(REPO_ROOT / ".env")

    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        raise ValueError(
            "GEMINI_API_KEY is not set. Please add it to the repository .env file."
        )

    model_name = os.environ.get("GEMINI_MODEL", "gemini-3.5-flash")
    client = genai.Client(api_key=api_key)
    audio_files = sorted(
        path for path in INPUT_DIR.glob("*") if path.suffix.lower() in MIME_TYPES
    )

    print(f"Found {len(audio_files)} voice notes in '{INPUT_DIR}'.")
    print(f"Processing with {model_name}...\n")

    records = []
    with tqdm(
        total=len(audio_files), desc="Processing voice notes", unit="recording"
    ) as progress:
        for audio_file in audio_files:
            progress.set_postfix_str(f"Processing: {audio_file.name}")
            result = process_voice_note(audio_file, client, model_name)
            records.append(result)
            progress.set_postfix_str(
                f"{audio_file.name} | {result['processing_time_sec']}s | "
                f"Lang: {result['detected_language']}"
            )
            progress.update(1)

    results = pd.DataFrame(records)
    print("\nVoice Notes Intelligence Summary:")
    print(
        results[
            ["file_name", "detected_language", "summary", "translation_english"]
        ].to_string(index=False)
    )
    export_results(results)


if __name__ == "__main__":
    main()
