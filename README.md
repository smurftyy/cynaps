# WA-Brain 🧠

Turn your WhatsApp self-chat into a structured Obsidian knowledge graph — fully offline.

## What It Does

If you are a student, there is a good chance your WhatsApp is already full of academic chaos: assignment reminders, lecture notes, deadline screenshots, random course updates, group chat announcements, and "I will organize this later" messages that never quite get organized.

WA-Brain turns your WhatsApp self-chat into a quiet little academic filing system. You send or forward a text message to yourself on WhatsApp, and WA-Brain listens for it, classifies it into the right course, summarizes it, and writes it into your Obsidian vault as a Markdown note.

Once it is running, your Obsidian vault starts filling up with course folders like `Courses/INS204/`, `Courses/CSC203/`, and `Courses/SEN201/`. Each imported WhatsApp message becomes a dated note. Each course gets its own hub note, and the top-level courses index links everything together with Obsidian `[[wikilinks]]`, so Graph View can show your courses, imported messages, and course hubs as connected knowledge nodes.

In plain English: WhatsApp becomes the capture tool, WA-Brain becomes the organizer, and Obsidian becomes the academic memory palace.

## How It Works

```text
WhatsApp Me Chat
      ↓
whatsapp-web.js listener
      ↓
FastAPI Pipeline
      ↓
ChromaDB + Gemma (Ollama)
      ↓
Obsidian Vault
      ↓
Graph View
```

The `listener/` app uses `whatsapp-web.js` to connect to WhatsApp Web. It only watches your "Me" chat, so it ignores normal chats and groups.

The `pipeline/` app is a FastAPI server. It receives each text message from the listener at `POST /ingest`.

ChromaDB stores sample course topics from your `seeds/` files. When a new message arrives, WA-Brain embeds the message and compares it with the seeded course examples.

Gemma runs locally through Ollama. It helps when the vector match is weak, and it also creates a short academic summary of the message.

The vault writer creates Obsidian-compatible Markdown notes with frontmatter, course folders, course index notes, and `[[wikilinks]]` so Obsidian's native graph can connect everything.

## Prerequisites

- Node.js v18+
- Python 3.10+
- Ollama installed and running (link: https://ollama.com)
- A pulled Ollama model (default: gemma3:4b) — command to pull it: `ollama pull gemma3:4b`
- An Obsidian vault already created on your machine
- WhatsApp account accessible via WhatsApp Web

## Setup

### 1. Clone the repo

```bash
git clone <your-repo-url> wa-brain
cd wa-brain
```

If you already have the project folder open, just make sure your terminal is at the project root:

```bash
pwd
```

You should see a path ending in `wa-brain`.

### 2. Configure your .env

Create a `.env` file at the project root. You can start by copying the example:

```bash
cp .env.example .env
```

Use values like these:

```env
VAULT_PATH=/home/your-name/Documents/Obsidian/University
OLLAMA_MODEL=gemma3:4b
OLLAMA_URL=http://localhost:11434
SIMILARITY_THRESHOLD=0.45
COURSE_CODES=INS204,CSC203,MTH201,DTS201,SEN201
```

`VAULT_PATH` is the path to your Obsidian vault folder. This is where WA-Brain will write notes.

`OLLAMA_MODEL` is the local Ollama model WA-Brain will use for fallback classification and summaries. The default is `gemma3:4b`.

`OLLAMA_URL` is the local Ollama server address. Most students should leave this as `http://localhost:11434`.

`SIMILARITY_THRESHOLD` controls how confident the ChromaDB classifier needs to be before it accepts a course match. `0.45` is a reasonable starting point.

`COURSE_CODES` is the comma-separated list of courses you want WA-Brain to recognize. These should match your real course codes.

### 3. Add your seed files

Seed files teach WA-Brain what each course is about. Each file lives in `seeds/`, and each line is one topic, concept, assignment type, or phrase related to that course.

For example, `seeds/INS204.txt` might look like this:

```text
systems development life cycle phases
requirements elicitation interviews and questionnaires
data flow diagrams for business processes
entity relationship modeling for information systems
feasibility analysis and cost benefit study
```

The naming convention matters: the filename must match the course code exactly, with `.txt` at the end.

For example:

```text
seeds/INS204.txt
seeds/CSC203.txt
seeds/MTH201.txt
```

If your `.env` contains `COURSE_CODES=INS204,CSC203,MTH201`, then those three files are the ones the seeder will use. A file named `InformationSystems.txt` would be skipped because it does not match a course code.

### 4. Install dependencies

Install the Node.js listener dependencies:

```bash
cd listener
npm install
cd ..
```

Create the Python virtual environment and install the pipeline dependencies:

```bash
cd pipeline
python3 -m venv venv
venv/bin/pip install fastapi "uvicorn[standard]" sentence-transformers chromadb python-dotenv requests pydantic
cd ..
```

On Windows, the virtual environment commands may look like this instead:

```powershell
cd pipeline
python -m venv venv
venv\Scripts\pip install fastapi "uvicorn[standard]" sentence-transformers chromadb python-dotenv requests pydantic
cd ..
```

### 5. Seed the vector database

Run the seeder from inside `pipeline/`:

```bash
cd pipeline
venv/bin/python seeder.py
```

This reads your files from `seeds/`, embeds every line, and stores the course examples in ChromaDB.

You usually only need to run this once. Re-run it when you add a new course, rename course codes, or improve your seed files.

### 6. Start the pipeline

In one terminal, start the FastAPI pipeline:

```bash
cd pipeline
venv/bin/uvicorn main:app --port 8000
```

You can check that it is alive by opening:

```text
http://localhost:8000/health
```

Keep this terminal open while using WA-Brain.

### 7. Start the WhatsApp listener

In a second terminal, start the WhatsApp listener:

```bash
cd listener
node index.js
```

The first time you run it, a QR code appears in your terminal. Open WhatsApp on your phone, go to linked devices, and scan the QR code just like you would for WhatsApp Web.

After login, you should see:

```text
WA Brain listener is ready
```

Keep this terminal open too. WA-Brain needs both the FastAPI pipeline and the WhatsApp listener running at the same time.

## Usage

Once both services are running, send or forward any academic text message to your WhatsApp "Me" chat.

Example message:

```text
Assignment 3 for information systems is due Friday. Submit on the portal.
```

WA-Brain will:

- receive the message from WhatsApp
- classify it into a course like `INS204`
- ask Gemma for a concise summary
- create a Markdown note in your Obsidian vault
- append the note to that course's index file

Your vault will start looking like this:

```text
Your Obsidian Vault/
└── Courses/
    ├── Courses-Index.md
    └── INS204/
        ├── INS204-Index.md
        └── 2026-05-06-143512.md
```

A generated note looks like this:

```markdown
---
tags: [INS204, auto-import]
date: 2026-05-06
source: whatsapp
---

# INS204 — 2026-05-06

## Summary
Assignment 3 for Information Systems is due Friday and must be submitted through the portal.

## Original Message
> Assignment 3 for information systems is due Friday. Submit on the portal.

---
**Course:** [[INS204-Index]]
```

Screenshot placeholder for your Obsidian graph view:

```text
[ Add screenshot here: Obsidian Graph View showing Courses-Index connected to course hubs and imported notes ]
```

### Backlog Sync

On every startup the listener automatically fetches up to 100 missed messages from your Me chat and processes them through the pipeline. This covers any messages sent during downtime. A `last_sync.json` file is created in `listener/` to track the last processed timestamp — this file is excluded from git.

## Customizing Course Codes

To add a new course, update three things:

1. Add the course code to `COURSE_CODES` in `.env`.
2. Create a matching seed file in `seeds/`.
3. Re-run `pipeline/seeder.py`.

Example:

```env
COURSE_CODES=INS204,CSC203,MTH201,DTS201,SEN201,CYB205
```

Then create:

```text
seeds/CYB205.txt
```

Add course-specific lines:

```text
network security fundamentals
public key cryptography and digital signatures
malware analysis and threat detection
access control models
incident response planning
```

Then re-seed:

```bash
cd pipeline
venv/bin/python seeder.py
```

Better seed files give better classification. Use phrases your lecturers actually use: assignment names, lecture topics, lab terms, textbook chapter themes, and common course vocabulary.

## Troubleshooting

- Ollama not responding → check `ollama serve` is running
- Messages going to Inbox/ → seed files are weak or model confidence is low, improve seed files
- QR code not appearing → delete .wwebjs_auth/ and restart listener
- Vault not updating → check VAULT_PATH in .env points to the correct folder

### "Can't connect at this time" when scanning QR (Linux)

This is a Chromium sandbox restriction on Linux. The listener handles
this automatically via platform detection. If you still see this error:

1. Stop the listener with Ctrl+C
2. Clear the auth cache:
   ```
   rm -rf listener/.wwebjs_auth listener/.wwebjs_cache
   ```
3. Restart: `node index.js`

If the error persists, install missing Chromium system dependencies:
```
sudo apt install -y libgbm-dev libasound2 libatk1.0-0 libcups2 libnss3
```

## Tech Stack

- `whatsapp-web.js` — connects the Node.js listener to WhatsApp Web.
- `qrcode-terminal` — prints the WhatsApp login QR code in your terminal.
- `axios` — sends message payloads from the listener to the FastAPI pipeline.
- `FastAPI` — provides the local `/ingest` and `/health` API endpoints.
- `Uvicorn` — runs the FastAPI server locally.
- `Pydantic` — validates incoming WhatsApp message payloads.
- `requests` — sends local HTTP requests from the Python pipeline to Ollama.
- `python-dotenv` — loads settings from `.env`.
- `sentence-transformers` — turns messages and seed phrases into embeddings.
- `ChromaDB` — stores course embeddings for similarity search.
- `Ollama` — runs the local Gemma model fully offline.
- `Gemma` — classifies uncertain messages and summarizes academic notes.
- `Obsidian` — stores the final Markdown notes and shows the knowledge graph.

## Contributing

Student projects get better when other students kick the tires. Fork the project, improve seed quality, add course packs, make setup smoother, or extend WA-Brain to support images, PDFs, voice notes, and richer Obsidian templates.

## License

MIT
