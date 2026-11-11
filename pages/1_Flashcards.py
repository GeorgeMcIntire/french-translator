import streamlit as st

import db
from auth import require_password

st.set_page_config(page_title="Flashcards", page_icon="🃏", layout="centered")
require_password()
st.title("🃏 Flashcards")

LEVELS = ["All", "A1", "A2", "B1", "B2", "C1", "C2"]
level = st.radio("Level", LEVELS, index=1, horizontal=True)
level_filter = None if level == "All" else level

def display_word(card: dict) -> str:
    article = (card["article_with_word"] or "").strip()
    word = card["word"]
    if not article or word in article:  # no article, or field already has the full form
        return article or word
    sep = "" if article.endswith(("'", "’")) else " "  # l'homme, not l' homme
    return f"{article}{sep}{word}"

def load_next(level_filter: str | None) -> None:
    st.session_state.fc_card = db.next_card(level_filter)
    st.session_state.fc_flipped = False


def answer(status: str, level_filter: str | None) -> None:
    db.record_card(st.session_state.fc_card["id"], status)
    load_next(level_filter)


def flip() -> None:
    st.session_state.fc_flipped = True


# New level selected (or first visit): load a fresh card
if st.session_state.get("fc_level") != level:
    st.session_state.fc_level = level
    load_next(level_filter)

stats = db.card_stats(level_filter)
st.progress(
    stats["known"] / stats["total"] if stats["total"] else 0.0,
    text=f"{stats['known']} known · {stats['learning']} learning · {stats['total']} total",
)

card = st.session_state.fc_card
if card is None:
    st.success("Every card at this level is marked as known.")
    st.stop()

with st.container(border=True):
    st.caption(f"{card['cefr_level']} · {card['pos']}")
    st.header(display_word(card))
    if st.session_state.fc_flipped:
        st.subheader(card["english"])
        if card["example_fr"]:
            st.markdown(f"*{card['example_fr']}*")
            st.caption(card["example_en"])

c1, c2 = st.columns(2)
c1.button("✅ Know it", on_click=answer, args=("known", level_filter), width="stretch")
if not st.session_state.fc_flipped:
    c2.button("Show answer", type="primary", on_click=flip, width="stretch")
else:
    c2.button("🔁 Still learning", on_click=answer, args=("learning", level_filter), width="stretch")