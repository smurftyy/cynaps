import base64
import os
import tempfile

import pdfplumber
import requests

try:
    from .config import COURSE_CODES, OLLAMA_MODEL, OLLAMA_URL
except ImportError:
    from config import COURSE_CODES, OLLAMA_MODEL, OLLAMA_URL


def analyze_media(media: dict, caption: str, course: str) -> str:
    mimetype = media.get("mimetype", "")
    filename = media.get("filename") or "unknown file"

    try:
        if mimetype.startswith("image/"):
            prompt = (
                f"This is an academic image or slide for a {course} course. "
                "Describe all academic content visible: topics, diagrams, formulas, "
                f"key terms. Be thorough. Caption from sender: {caption}"
            )
            response = requests.post(
                f"{OLLAMA_URL}/api/generate",
                json={
                    "model": OLLAMA_MODEL,
                    "prompt": prompt,
                    "images": [media["data"]],
                    "stream": False,
                },
                timeout=60,
            )
            response.raise_for_status()
            return response.json().get("response", "").strip()

        elif mimetype == "application/pdf":
            tmp_path = None
            try:
                with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as f:
                    f.write(base64.b64decode(media["data"]))
                    tmp_path = f.name
                with pdfplumber.open(tmp_path) as pdf:
                    text = "\n".join(p.extract_text() or "" for p in pdf.pages)
            finally:
                if tmp_path:
                    os.unlink(tmp_path)

            if not text.strip():
                return f"PDF received but no text could be extracted. Filename: {filename}"

            return summarize_with_gemma(text[:3000], course)

        else:
            return f"File received: {filename} ({mimetype})"

    except Exception as error:
        print(f"analyze_media error: {error}")
        return caption or media.get("filename") or "unknown file"


def classify_with_gemma(message: str) -> str:
    allowed_codes = ", ".join(COURSE_CODES)
    prompt = (
        "You are classifying an academic WhatsApp message into a course code.\n"
        f"Valid course codes: {allowed_codes}\n"
        'If none match, return "UNCLASSIFIED".\n'
        "Return only the course code with no explanation, punctuation, or extra text.\n"
        "Choose exactly one value from the valid course codes above or UNCLASSIFIED.\n\n"
        f"Message:\n{message}"
    )

    try:
        response = requests.post(
            f"{OLLAMA_URL}/api/generate",
            json={
                "model": OLLAMA_MODEL,
                "prompt": prompt,
                "stream": False,
            },
            timeout=60,
        )
        response.raise_for_status()

        value = response.json().get("response", "").strip().upper()
        valid_codes = {code.upper() for code in COURSE_CODES}

        if value in valid_codes or value == "UNCLASSIFIED":
            return value

        return "UNCLASSIFIED"
    except Exception as error:
        print(f"Gemma classification error: {error}")
        return "UNCLASSIFIED"


def summarize_with_gemma(message: str, course: str, media_description: str = None) -> str:
    if media_description:
        prompt = (
            f"You are summarizing academic content for the course {course}.\n"
            "Write a concise academic summary.\n"
            "Constraints:\n- Maximum 3 sentences\n- Preserve technical terms\n- No filler phrases\n\n"
            f"Media content: {media_description}\n"
            f"Caption: {message}"
        )
    else:
        prompt = (
            f"You are summarizing an academic message for the course {course}.\n"
            "Write a concise academic summary.\n"
            "Constraints:\n"
            "- Maximum 3 sentences\n"
            "- Preserve technical terms\n"
            "- No filler phrases\n\n"
            f"Message:\n{message}"
        )

    try:
        response = requests.post(
            f"{OLLAMA_URL}/api/generate",
            json={
                "model": OLLAMA_MODEL,
                "prompt": prompt,
                "stream": False,
            },
            timeout=300,
        )
        response.raise_for_status()
        return response.json().get("response", "").strip()
    except Exception as error:
        print(f"Gemma summarization error: {error}")
        return message


if __name__ == "__main__":
    result = classify_with_gemma(
        "Assignment 3 for information systems is due Friday. Submit on the portal."
    )
    print(result)
