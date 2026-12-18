# French Translator

An English ↔ French translator and tutor built with Claude Haiku and Streamlit, deployed on Modal.

Paste a word, phrase or paragraph and you get:

- **A fast translation**, streamed as it's written.
- **The same meaning in three registers**: casual, moderate and formal, with notes on what changed (tu/vous, vocabulary, structure).
- **Corrections** to your French input, with each error explained in simple French.
- **Other ways to say it** for French input.
- **Related words and example sentences** for single words and short expressions.
- **Pronunciation** of the French side through ElevenLabs text-to-speech.
- **History** of past translations in the sidebar.

A second page, **Flashcards**, drills French vocabulary by CEFR level (A1–C2), showing the words you're still learning again after 10 minutes.

## How it works

Each translation makes two Claude calls in parallel:

1. A short streaming call returns the plain translation, so text appears within about a second.
2. A structured call (`messages.parse` into a Pydantic model) returns the registers, corrections, alternatives and examples.

Before either call, a local language check with `lingua` catches text in the wrong direction (for example French entered as English) and offers to switch.

## Project layout

| File | Purpose |
|---|---|
| `app.py` | Main Streamlit page: input, results and history |
| `pages/1_Flashcards.py` | Flashcard page |
| `translator.py` | Claude calls, prompts and the `TranslationResult` schema |
| `langcheck.py` | Local English/French detection |
| `tts.py` | ElevenLabs text-to-speech, cached on disk so each text is generated once |
| `db.py` | SQLite storage for translations, flashcard words and progress |
| `auth.py` | Single-password gate (off when `APP_PASSWORD` is unset) |
| `import_words.py` | One-off import of the flashcard word list |
| `serve.py` | Modal deployment |
| `main.py` | Command-line timing check for `translate()` |

## Run locally

Requires Python 3.13 and [uv](https://docs.astral.sh/uv/).

1. Install dependencies:
   ```bash
   uv sync
   ```
2. Create a `.env` file:
   ```bash
   ANTHROPIC_API_KEY=sk-ant-...
   FRENCH_SPEAKING_KEY=...          # ElevenLabs API key, for pronunciation
   # APP_PASSWORD=...               # optional; leave unset to skip the login locally
   ```
3. Start the app:
   ```bash
   uv run streamlit run app.py
   ```

### Optional settings

| Variable | Default | Purpose |
|---|---|---|
| `ELEVENLABS_VOICE_ID` | ElevenLabs sample voice | Voice used for pronunciation |
| `ELEVENLABS_MODEL` | `eleven_v4_turbo` | ElevenLabs model |
| `DB_PATH` | `./translations.db` | SQLite database location |
| `AUDIO_DIR` | `./.audio_cache` | Cached audio location |

## Flashcard data

The word list is not included in this repo. To use the Flashcards page, put a `french.json` file in the project folder and run:

```bash
uv run python import_words.py
```

`french.json` must be a list of objects with these fields: `word`, `article_with_word`, `cefr_level`, `english_translation`, `example_sentence_native`, `example_sentence_english`, `pos`, `word_frequency` and `useful_for_flashcard`.

## Deploy to Modal

`serve.py` runs Streamlit inside a single Modal container, with the SQLite database and audio cache on a Modal Volume.

1. Create three Modal secrets:

   | Secret | Key |
   |---|---|
   | `anthropic-secret` | `FRENCH_KEY` (Anthropic API key) |
   | `translator-password` | `FRENCH_PASSWORD` (app password) |
   | `ELEVEN_SECRETS` | `FRENCH_SPEAKING_KEY` (ElevenLabs API key) |

2. Regenerate `requirements.txt` after changing dependencies:
   ```bash
   uv export --no-dev --no-hashes --no-emit-project -o requirements.txt
   ```
3. Test, then deploy:
   ```bash
   uv run modal serve serve.py
   uv run modal deploy serve.py
   ```

The app runs in at most one container, so SQLite never has competing writers, and the container stays warm for 15 minutes after the last request.
