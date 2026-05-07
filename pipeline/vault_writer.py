import os
from datetime import datetime
from pathlib import Path

try:
    from . import config
except ImportError:
    import config


def _ensure_course_hub(vault_path: Path, course: str) -> None:
    courses_dir = vault_path / "Courses"
    courses_dir.mkdir(parents=True, exist_ok=True)

    courses_index = courses_dir / "Courses-Index.md"
    link = f"[[{course}-Index]]"

    if not courses_index.exists():
        courses_index.write_text(
            "# Courses Hub\n\n"
            "Course indexes collected here.\n\n"
            "## Courses\n\n"
            f"- {link}\n",
            encoding="utf-8",
        )
        return

    content = courses_index.read_text(encoding="utf-8")
    if link not in content:
        with courses_index.open("a", encoding="utf-8") as index_file:
            index_file.write(f"- {link}\n")


def write_note(course: str, original: str, summary: str, timestamp: int) -> str:
    vault_path = Path(os.path.expanduser(config.VAULT_PATH))

    if course == "UNCLASSIFIED":
        course_dir = vault_path / "Inbox"
    else:
        course_dir = vault_path / "Courses" / course

    course_dir.mkdir(parents=True, exist_ok=True)

    message_time = datetime.fromtimestamp(timestamp)
    date = message_time.strftime("%Y-%m-%d")
    time_id = message_time.strftime("%H%M%S")
    note_filename = f"{date}-{time_id}.md"
    note_path = course_dir / note_filename

    quoted_original = original.replace("\n", "\n> ")
    note_path.write_text(
        "---\n"
        f"tags: [{course}, auto-import]\n"
        f"date: {date}\n"
        "source: whatsapp\n"
        "---\n\n"
        f"# {course} — {date}\n\n"
        "## Summary\n"
        f"{summary}\n\n"
        "## Original Message\n"
        f"> {quoted_original}\n\n"
        "---\n"
        f"**Course:** [[{course}-Index]]\n",
        encoding="utf-8",
    )

    index_path = course_dir / f"{course}-Index.md"
    if not index_path.exists():
        index_path.write_text(
            "---\n"
            f"tags: [{course}, hub]\n"
            "---\n\n"
            f"# {course} Hub\n\n"
            f"All notes for [[{course}]] collected here.\n\n"
            "## Notes\n\n",
            encoding="utf-8",
        )

    note_title = note_filename.removesuffix(".md")
    with index_path.open("a", encoding="utf-8") as index_file:
        index_file.write(f"- [[{note_title}]] — {date}\n")

    if course != "UNCLASSIFIED":
        _ensure_course_hub(vault_path, course)

    return str(note_path)
