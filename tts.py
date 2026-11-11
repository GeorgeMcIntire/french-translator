"""ElevenLabs text-to-speech with a disk cache: each text is generated once."""

import hashlib
import os
from pathlib import Path

from elevenlabs.client import ElevenLabs

DEFAULT_VOICE = "JBFqnCBsd6RMkjVDRZzb"  # ElevenLabs sample voice; set ELEVENLABS_VOICE_ID for French
DEFAULT_MODEL = "eleven_v4_turbo"


class Speaker:
    def __init__(self, client: ElevenLabs | None = None) -> None:
        api_key = os.getenv("FRENCH_SPEAKING_KEY")
        if not client and not api_key:
            raise RuntimeError("ELEVENLABS_API_KEY is not set in the environment")
        self._client = client or ElevenLabs(api_key=api_key)
        self.voice_id = os.getenv("ELEVENLABS_VOICE_ID", DEFAULT_VOICE)
        self.model_id = os.getenv("ELEVENLABS_MODEL", DEFAULT_MODEL)
        self.cache_dir = Path(os.getenv("AUDIO_DIR", Path(__file__).parent / ".audio_cache"))
        self.cache_dir.mkdir(parents=True, exist_ok=True)

    def _path(self, text: str) -> Path:
        key = hashlib.sha256(f"{self.voice_id}|{self.model_id}|{text}".encode()).hexdigest()[:32]
        return self.cache_dir / f"{key}.mp3"

    def speak(self, text: str) -> bytes:
        """Return MP3 bytes for text, generating them only on a cache miss."""
        text = text.strip()
        path = self._path(text)
        if path.exists():
            return path.read_bytes()
        chunks = self._client.text_to_speech.convert(
            text=text,
            voice_id=self.voice_id,
            model_id=self.model_id,
            output_format="mp3_44100_128",
        )
        audio = b"".join(chunks)
        tmp = path.with_suffix(".tmp")
        tmp.write_bytes(audio)
        tmp.replace(path)  # atomic: no half-written files in the cache
        return audio