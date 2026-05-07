from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient


@pytest.fixture
def client():
    from main import app
    return TestClient(app)


def test_ingest_text_only_calls_classify_with_body(client):
    with patch("main.write_note", return_value="/vault/CSC203/note.md"), \
         patch("main.summarize_with_gemma", return_value="Summary"), \
         patch("main.classify", return_value=("CSC203", 0.85)) as mock_classify:
        response = client.post("/ingest", json={
            "body": "Lecture on binary trees",
            "timestamp": 1746614400,
            "hasMedia": False,
            "type": "chat",
        })

    assert response.status_code == 200
    assert response.json()["course"] == "CSC203"
    mock_classify.assert_called_once_with("Lecture on binary trees")


def test_ingest_text_only_does_not_call_analyze_media(client):
    with patch("main.write_note", return_value="/vault/CSC203/note.md"), \
         patch("main.summarize_with_gemma", return_value="Summary"), \
         patch("main.classify", return_value=("CSC203", 0.85)), \
         patch("main.analyze_media") as mock_analyze:
        client.post("/ingest", json={
            "body": "Lecture on binary trees",
            "timestamp": 1746614400,
            "hasMedia": False,
            "type": "chat",
        })

    mock_analyze.assert_not_called()


def test_ingest_image_with_caption_analyze_media_before_classify(client):
    with patch("main.write_note", return_value="/vault/CSC203/note.md"), \
         patch("main.summarize_with_gemma", return_value="Summary"), \
         patch("main.classify", return_value=("CSC203", 0.85)), \
         patch("main.analyze_media", return_value="Binary tree diagram") as mock_analyze:
        response = client.post("/ingest", json={
            "body": "From today's lecture",
            "timestamp": 1746614400,
            "hasMedia": True,
            "type": "image",
            "media": {"mimetype": "image/jpeg", "data": "abc123", "filename": None},
        })

    assert response.status_code == 200
    mock_analyze.assert_called_once_with(
        {"mimetype": "image/jpeg", "data": "abc123", "filename": None},
        "From today's lecture",
        "UNKNOWN",
    )


def test_ingest_image_no_caption_classifies_with_media_description(client):
    with patch("main.write_note", return_value="/vault/Inbox/note.md"), \
         patch("main.summarize_with_gemma", return_value="Summary"), \
         patch("main.classify", return_value=("UNCLASSIFIED", 0.0)) as mock_classify, \
         patch("main.analyze_media", return_value="Diagram of binary search tree"):
        client.post("/ingest", json={
            "body": "",
            "timestamp": 1746614400,
            "hasMedia": True,
            "type": "image",
            "media": {"mimetype": "image/jpeg", "data": "abc123", "filename": None},
        })

    mock_classify.assert_called_once_with("Diagram of binary search tree")


def test_ingest_image_summarize_receives_media_description(client):
    with patch("main.write_note", return_value="/vault/CSC203/note.md"), \
         patch("main.summarize_with_gemma", return_value="Summary") as mock_summarize, \
         patch("main.classify", return_value=("CSC203", 0.85)), \
         patch("main.analyze_media", return_value="Binary tree diagram"):
        client.post("/ingest", json={
            "body": "see this slide",
            "timestamp": 1746614400,
            "hasMedia": True,
            "type": "image",
            "media": {"mimetype": "image/jpeg", "data": "abc123", "filename": None},
        })

    mock_summarize.assert_called_once_with("see this slide", "CSC203", "Binary tree diagram")


def test_ingest_empty_body_no_media_is_skipped(client):
    response = client.post("/ingest", json={
        "body": "",
        "timestamp": 1746614400,
        "hasMedia": False,
        "type": "chat",
    })
    assert response.json()["status"] == "skipped"


def test_ingest_unsupported_type_is_skipped(client):
    response = client.post("/ingest", json={
        "body": "hello",
        "timestamp": 1746614400,
        "hasMedia": False,
        "type": "sticker",
    })
    assert response.json()["status"] == "skipped"


def test_ingest_document_type_accepted(client):
    with patch("main.write_note", return_value="/vault/INS204/note.md"), \
         patch("main.summarize_with_gemma", return_value="Summary"), \
         patch("main.classify", return_value=("INS204", 0.80)), \
         patch("main.analyze_media", return_value="PDF content summary"):
        response = client.post("/ingest", json={
            "body": "",
            "timestamp": 1746614400,
            "hasMedia": True,
            "type": "document",
            "media": {"mimetype": "application/pdf", "data": "abc", "filename": "brief.pdf"},
        })

    assert response.status_code == 200
    assert response.json()["status"] == "ok"
