from concurrent.futures import ThreadPoolExecutor

import anthropic
import pydantic
import streamlit as st
from dotenv import load_dotenv
import langcheck
import time
from auth import require_password
import db
from translator import TranslationResult, stream_translation, translate
import tts

st.set_page_config(page_title="Translator", page_icon="🇫🇷", layout="wide")
require_password()
load_dotenv()



@st.cache_resource
def get_client() -> anthropic.Anthropic:
    return anthropic.Anthropic(timeout=45.0, max_retries=1)

@st.cache_resource
def get_speaker() -> tts.Speaker:
    return tts.Speaker()


def speak_button(text: str, key: str) -> None:
    if st.button("🔊", key=key, help="Play pronunciation"):
        try:
            st.audio(get_speaker().speak(text), format="audio/mp3", autoplay=True)
        except Exception as e:
            st.error(f"Audio error: {e}")


def render(result: TranslationResult) -> None:
    with st.container(border=True):
        st.caption("French → English" if st.session_state.target == "English" else "English → French")
        st.subheader(result.translation)
        # Always speak the French side: the translation (EN→FR) or the corrected French input (FR→EN)
        french_text = result.translation if st.session_state.target == "French" else result.corrected_source
        speak_button(french_text, "tts_main")

    if result.fixes and st.session_state.target == "English":
        with st.container(border=True):
            st.markdown("**✏️ Corrected original**")
            st.markdown(f"> {result.corrected_source}")
            for fix in result.fixes:
                st.markdown(f"- ~~{fix.original}~~ → **{fix.corrected}**: {fix.explanation}")

    if st.session_state.target == "English" and result.french_alternatives:
        st.markdown("**Autres façons de le dire**")
        for col, alt in zip(st.columns(len(result.french_alternatives)), result.french_alternatives):
            with col.container(border=True):
                st.markdown(f"**{alt.text}**")
                st.caption(alt.note)

    if st.session_state.target == "French":
        
        st.markdown("**By register**")
        r = result.registers
        for col, (label, alt) in zip(
            st.columns(3),
            [("😎 Casual", r.casual), ("🙂 Moderate", r.moderate), ("🎩 Formal", r.formal)],
        ):
            with col.container(border=True):
                st.caption(label)
                st.markdown(f"**{alt.text}**")
                st.caption(alt.note)

    if st.session_state.target == "French" and (result.related_words or result.examples):
        words_tab, examples_tab = st.tabs(["Related words", "Examples"])
        with words_tab:
            for w in result.related_words:
                st.markdown(f"**{w.word}**: {w.meaning}")
        with examples_tab:
            for ex in result.examples:
                st.markdown(f"**{ex.sentence}**")
                st.caption(ex.meaning)

def load_from_history(translation_id: int) -> None:
    saved = db.get(translation_id)
    if saved:
        st.session_state.target, st.session_state.result = saved

def flip_direction() -> None:
    st.session_state.direction = (
        "French2English" if st.session_state.direction == "English2French" else "English2French"
    )

st.title("🇫🇷 French Translator")
col1, col2 = st.columns([2, 3], gap="large")

with col1:
    text = st.text_area("Text Box", height=200, placeholder="Enter text to translate here...")
    col11, col12 = st.columns([1, 2])
    with col11:
        translate_button = st.button("Translate", type="primary")
    with col12:
        eng2fra = st.radio(
            "Select translation direction",
            ("English2French", "French2English"),
            index=0,
            horizontal=True,
            key ="direction"
        )

with col2:
    slot = st.empty()

    if translate_button and text.strip():
        target = "French" if eng2fra == "English2French" else "English"
        source = "English" if target == "French" else "French"

        if langcheck.is_wrong_language(text, expected=source):
            other = "French2English" if eng2fra == "English2French" else "English2French"
            st.warning(f"This looks like {target}, not {source}.")
            st.button(f"↔ Switch to {other}", on_click=flip_direction)
        else:
            client = get_client()
            try:
                t0 = time.perf_counter()
                with ThreadPoolExecutor(max_workers=1) as executor:
                    # Start the full structured call now so it runs while the quick translation streams
                    future = executor.submit(translate, client, text, source, target)
                    with slot.container(border=True):
                        quick = st.write_stream(stream_translation(client, text, source, target))
                        st.caption("Loading corrections and examples...")
                    print(f"[translate] quick done {time.perf_counter() - t0:.1f}s", flush=True)

                    result = future.result()
                print(f"[translate] full done {time.perf_counter() - t0:.1f}s", flush=True)

                result = result.model_copy(update={"translation": quick.strip()})
                st.session_state.result = result
                st.session_state.target = target
                db.save(text, target, result)
                print("[translate] saved", flush=True)
            except pydantic.ValidationError:
                st.error("Response was cut off. Try a shorter text.")
            except Exception as e:
                st.error(f"{type(e).__name__}: {e}")

    if "result" in st.session_state:
        slot.empty()
        with slot.container():
            render(st.session_state.result)
    else:
        slot.info("Your translation will appear here.")
    
with st.sidebar:
    st.header("History")
    rows = db.list_recent()
    if not rows:
        st.caption("No translations yet.")
    for row in rows:
        direction = "EN→FR" if row["target_language"] == "French" else "FR→EN"
        marker = "✏️ " if row["had_errors"] else ""
        preview = row["source_text"].replace("\n", " ")[:40]
        st.button(
            f"{marker}{direction} · {preview}",
            key=f"hist_{row['id']}",
            help=f"{row['translation']}\n\n{row['created_at']}",
            on_click=load_from_history,
            args=(row["id"],),
            width="stretch",
        )