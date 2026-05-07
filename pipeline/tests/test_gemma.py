import base64
from unittest.mock import MagicMock, patch

import pytest


def test_analyze_media_image_sends_images_field():
    from gemma import analyze_media

    mock_response = MagicMock()
    mock_response.json.return_value = {"response": "Binary tree slide"}
    mock_response.raise_for_status.return_value = None

    with patch("gemma.requests.post", return_value=mock_response) as mock_post:
        media = {"mimetype": "image/jpeg", "data": "abc123base64", "filename": "slide.jpg"}
        result = analyze_media(media, "Check this out", "CSC203")

    assert isinstance(result, str)
    assert len(result) > 0
    call_json = mock_post.call_args[1]["json"]
    assert "images" in call_json
    assert call_json["images"] == ["abc123base64"]


def test_analyze_media_pdf_with_text():
    from gemma import analyze_media

    mock_page = MagicMock()
    mock_page.extract_text.return_value = "Assignment 3 details on ER diagrams"

    mock_pdf_cm = MagicMock()
    mock_pdf_cm.__enter__.return_value.pages = [mock_page]

    mock_response = MagicMock()
    mock_response.json.return_value = {"response": "Assignment summary"}
    mock_response.raise_for_status.return_value = None

    with patch("gemma.pdfplumber.open", return_value=mock_pdf_cm), \
         patch("gemma.requests.post", return_value=mock_response), \
         patch("gemma.os.unlink") as mock_unlink:
        fake_bytes = base64.b64encode(b"%PDF-1.4 fake").decode()
        media = {"mimetype": "application/pdf", "data": fake_bytes, "filename": "brief.pdf"}
        result = analyze_media(media, "", "INS204")

    assert isinstance(result, str)
    assert len(result) > 0
    assert mock_unlink.called


def test_analyze_media_pdf_no_text_returns_placeholder():
    from gemma import analyze_media

    mock_page = MagicMock()
    mock_page.extract_text.return_value = None

    mock_pdf_cm = MagicMock()
    mock_pdf_cm.__enter__.return_value.pages = [mock_page]

    with patch("gemma.pdfplumber.open", return_value=mock_pdf_cm):
        fake_bytes = base64.b64encode(b"%PDF-1.4 image-only").decode()
        media = {"mimetype": "application/pdf", "data": fake_bytes, "filename": "diagram.pdf"}
        result = analyze_media(media, "", "INS204")

    assert "diagram.pdf" in result
    assert "no text" in result.lower()


def test_analyze_media_other_mimetype_returns_filename_string():
    from gemma import analyze_media

    media = {"mimetype": "audio/ogg", "data": "abc", "filename": "voice.ogg"}
    result = analyze_media(media, "", "CSC203")

    assert "voice.ogg" in result
    assert "audio/ogg" in result


def test_analyze_media_none_filename_other_mimetype():
    from gemma import analyze_media

    media = {"mimetype": "video/mp4", "data": "abc", "filename": None}
    result = analyze_media(media, "", "CSC203")

    assert "unknown file" in result
    assert "video/mp4" in result


def test_analyze_media_exception_returns_caption_fallback():
    from gemma import analyze_media

    with patch("gemma.requests.post", side_effect=Exception("Ollama down")):
        media = {"mimetype": "image/png", "data": "abc", "filename": None}
        result = analyze_media(media, "my caption", "CSC203")

    assert result == "my caption"


def test_analyze_media_exception_no_caption_returns_filename_fallback():
    from gemma import analyze_media

    with patch("gemma.requests.post", side_effect=Exception("Ollama down")):
        media = {"mimetype": "image/png", "data": "abc", "filename": "photo.png"}
        result = analyze_media(media, "", "CSC203")

    assert result == "photo.png"


def test_summarize_with_media_description_uses_media_prompt():
    from gemma import summarize_with_gemma

    mock_response = MagicMock()
    mock_response.json.return_value = {"response": "Summary of slide content"}
    mock_response.raise_for_status.return_value = None

    with patch("gemma.requests.post", return_value=mock_response) as mock_post:
        result = summarize_with_gemma("", "CSC203", "Binary tree diagram")

    call_json = mock_post.call_args[1]["json"]
    assert "Media content: Binary tree diagram" in call_json["prompt"]
    assert "Caption:" in call_json["prompt"]
    assert isinstance(result, str)


def test_summarize_without_media_description_uses_message_prompt():
    from gemma import summarize_with_gemma

    mock_response = MagicMock()
    mock_response.json.return_value = {"response": "Original summary"}
    mock_response.raise_for_status.return_value = None

    with patch("gemma.requests.post", return_value=mock_response) as mock_post:
        result = summarize_with_gemma("Check the lecture notes", "INS204")

    call_json = mock_post.call_args[1]["json"]
    assert "Media content" not in call_json["prompt"]
    assert "Check the lecture notes" in call_json["prompt"]


def test_summarize_fallback_returns_original_message():
    from gemma import summarize_with_gemma

    with patch("gemma.requests.post", side_effect=Exception("Ollama down")):
        result = summarize_with_gemma("original message text", "CSC203")

    assert result == "original message text"
