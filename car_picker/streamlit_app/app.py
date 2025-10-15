from __future__ import annotations

from html import escape
from pathlib import Path
from typing import Dict, List, Optional

import streamlit as st

if __package__:
    from . import i18n, state
    from .i18n import LANG_CHOICES, LANG_EN, LANG_KO, t
    from .question_bank import QuestionBank
else:
    # When executed directly (e.g., `streamlit run app.py`), load sibling modules via package name.
    import importlib
    import sys

    CURRENT_DIR = Path(__file__).resolve().parent
    PACKAGE_NAME = CURRENT_DIR.name
    PARENT_DIR = CURRENT_DIR.parent
    if str(PARENT_DIR) not in sys.path:
        sys.path.insert(0, str(PARENT_DIR))

    i18n = importlib.import_module(f"{PACKAGE_NAME}.i18n")  # type: ignore[import]
    state = importlib.import_module(f"{PACKAGE_NAME}.state")  # type: ignore[import]
    QuestionBank = importlib.import_module(f"{PACKAGE_NAME}.question_bank").QuestionBank  # type: ignore[import]
    LANG_CHOICES = i18n.LANG_CHOICES  # type: ignore[attr-defined]
    LANG_EN = i18n.LANG_EN  # type: ignore[attr-defined]
    LANG_KO = i18n.LANG_KO  # type: ignore[attr-defined]
    t = i18n.t  # type: ignore[attr-defined]

BASE_DIR = Path(__file__).resolve().parents[1]
MANIFEST_PATH = BASE_DIR / "manifest.json"


def inject_custom_style() -> None:
    if st.session_state.get("_car_picker_custom_style_injected"):
        return
    st.session_state["_car_picker_custom_style_injected"] = True
    st.markdown(
        """
        <style>
        .status-cards {
            display: flex;
            flex-wrap: wrap;
            gap: 1rem;
            margin: 1rem 0 2rem;
        }
        .status-card {
            flex: 1;
            min-width: 180px;
            padding: 1rem 1.25rem;
            border-radius: 18px;
            background: linear-gradient(135deg, rgba(59,130,246,0.9), rgba(56,189,248,0.9));
            color: #ffffff;
            box-shadow: 0 18px 40px rgba(15,23,42,0.18);
            position: relative;
            overflow: hidden;
        }
        .status-card::after {
            content: "";
            position: absolute;
            inset: 0;
            background: radial-gradient(circle at top right, rgba(255,255,255,0.35), transparent 55%);
            opacity: 0.65;
        }
        .status-card .status-label {
            font-size: 0.8rem;
            letter-spacing: 0.06em;
            text-transform: uppercase;
            opacity: 0.85;
            z-index: 1;
            position: relative;
        }
        .status-card .status-value {
            display: block;
            margin-top: 0.4rem;
            font-size: 1.9rem;
            font-weight: 700;
            z-index: 1;
            position: relative;
        }
        .status-card .status-caption {
            display: block;
            margin-top: 0.35rem;
            font-size: 0.75rem;
            opacity: 0.85;
            z-index: 1;
            position: relative;
        }
        .status-card:nth-child(2) {
            background: linear-gradient(135deg, rgba(99,102,241,0.95), rgba(168,85,247,0.9));
        }
        .status-card:nth-child(3) {
            background: linear-gradient(135deg, rgba(16,185,129,0.9), rgba(20,184,166,0.9));
        }
        .question-image-wrapper {
            display: flex;
            justify-content: center;
            margin: 1.75rem auto 1.25rem;
            max-width: min(520px, 65vw);
        }
        .question-image-wrapper img {
            width: 100% !important;
            height: auto;
            border-radius: 18px;
            box-shadow: 0 22px 40px rgba(15,23,42,0.22);
        }
        [data-testid="stButton"] > button {
            border-radius: 14px;
            border: 1px solid transparent;
            padding: 0.75rem 0.5rem;
            font-weight: 600;
            background: linear-gradient(135deg, rgba(241,245,249,0.95), rgba(226,232,240,0.95));
            color: #0f172a;
            transition: transform 0.12s ease, box-shadow 0.12s ease;
        }
        [data-testid="stButton"] > button:hover:not(:disabled) {
            transform: translateY(-1px);
            box-shadow: 0 14px 30px rgba(15,23,42,0.18);
        }
        [data-testid="stButton"] > button:disabled {
            background: rgba(148,163,184,0.22);
            color: rgba(15,23,42,0.45);
            border-color: transparent;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_status_cards(cards: List[Dict[str, Optional[str]]]) -> None:
    card_html_parts = []
    for card in cards:
        label = escape(card.get("label") or "")
        value = escape(card.get("value") or "")
        caption = card.get("caption")
        caption_html = f"<span class='status-caption'>{escape(caption)}</span>" if caption else ""
        card_html_parts.append(
            f"<div class='status-card'><span class='status-label'>{label}</span>"
            f"<span class='status-value'>{value}</span>{caption_html}</div>"
        )
    if card_html_parts:
        st.markdown(f"<div class='status-cards'>{''.join(card_html_parts)}</div>", unsafe_allow_html=True)


@st.cache_resource(show_spinner=False)
def load_question_bank(manifest_path: Path) -> QuestionBank:
    return QuestionBank.from_manifest(manifest_path)


def main() -> None:
    st.set_page_config(page_title=t("app_title", LANG_KO), layout="wide")
    inject_custom_style()
    quiz_state = state.ensure_state()

    current_language = quiz_state.get("language", LANG_KO)
    lang_codes = [code for code, _ in LANG_CHOICES]
    lang_labels = {code: label for code, label in LANG_CHOICES}

    selected_language = st.sidebar.radio(
        t("sidebar_language", current_language),
        options=lang_codes,
        format_func=lambda code: lang_labels.get(code, code),
        index=lang_codes.index(current_language) if current_language in lang_codes else 0,
    )
    if selected_language != current_language:
        state.set_language(selected_language)
        current_language = selected_language

    if st.sidebar.button(t("sidebar_new_game", current_language), use_container_width=True):
        state.reset(language=current_language)
        quiz_state = state.ensure_state()

    st.sidebar.caption(t("sidebar_round_info", current_language))

    try:
        question_bank = load_question_bank(MANIFEST_PATH)
    except FileNotFoundError:
        st.error(t("manifest_missing", current_language))
        return
    except ValueError as exc:
        st.error(str(exc))
        return

    round_length = quiz_state.get("round_length", state.ROUND_LENGTH)
    if question_bank.size < round_length:
        st.error(t("not_enough_questions", current_language))
        return

    st.title(t("app_title", current_language))
    st.caption(t("start_instructions", current_language))

    if state.is_round_over():
        render_round_summary(current_language)
        return

    current_question = state.get_current_question()
    if current_question is None:
        try:
            next_question = question_bank.get_question(exclude_ids=state.get_used_record_ids())
        except ValueError as exc:
            st.error(str(exc))
            return
        state.set_current_question(next_question)
        current_question = state.get_current_question()

    render_active_question(current_question, current_language)


def render_active_question(question: Dict[str, object], language: str) -> None:
    history = state.get_history()
    round_length = state.ensure_state().get("round_length", state.ROUND_LENGTH)
    current_index = len(history) + 1
    score = state.get_score()
    answered = len(history)
    accuracy_value = f"{score / answered:.0%}" if answered else "-"

    render_status_cards(
        [
            {
                "label": t("status_progress_label", language),
                "value": f"{current_index} / {round_length}",
                "caption": t("sidebar_round_info", language),
            },
            {
                "label": t("status_correct_label", language),
                "value": str(score),
            },
            {
                "label": t("status_accuracy_label", language),
                "value": accuracy_value,
            },
        ]
    )

    image_path = BASE_DIR / question["image"]
    caption = build_answer_label(question, language) if question.get("selected_id") else None
    left_spacer, image_col, right_spacer = st.columns([1, 2, 1], gap="small")
    with image_col:
        st.markdown("<div class='question-image-wrapper'>", unsafe_allow_html=True)
        st.image(str(image_path), use_container_width=True, caption=caption)
        st.markdown("</div>", unsafe_allow_html=True)

    st.markdown(f"**{t('answer_prompt', language)}**")

    options: List[Dict[str, object]] = question["options"]
    disabled = question.get("selected_id") is not None
    for row_start in range(0, len(options), 5):
        row_columns = st.columns(5)
        for offset in range(5):
            option_index = row_start + offset
            if option_index >= len(options):
                break
            option = options[option_index]
            label = option["labels"].get(language) or option["labels"].get(LANG_EN)
            display_index = option_index + 1
            button_text = t("option_index_prefix", language).format(index=display_index, label=label)
            key = f"option-{question['question_id']}-{option['id']}"
            with row_columns[offset]:
                if st.button(button_text, key=key, use_container_width=True, disabled=disabled):
                    state.record_answer(option["id"])
                    st.rerun()

    if question.get("selected_id") is not None:
        feedback_correct = question.get("is_correct")
        correct_option = next((opt for opt in options if opt["id"] == question["correct_id"]), None)
        correct_label = correct_option["labels"].get(language) if correct_option else ""
        if feedback_correct:
            st.success(t("correct_feedback", language))
        else:
            st.error(f"{t('incorrect_feedback', language)} {correct_label}")

        if st.button(t("next_question", language), key=f"next-{question['question_id']}"):
            state.advance_question()
            st.rerun()


def render_round_summary(language: str) -> None:
    history = state.get_history()
    score = state.get_score()
    round_length = state.ensure_state().get("round_length", state.ROUND_LENGTH)
    accuracy = score / round_length if round_length else 0.0

    st.subheader(t("round_complete_title", language))
    render_status_cards(
        [
            {
                "label": t("status_progress_label", language),
                "value": str(round_length),
                "caption": t("round_complete_score", language).format(score=score, total=round_length),
            },
            {
                "label": t("status_correct_label", language),
                "value": str(score),
            },
            {
                "label": t("status_accuracy_label", language),
                "value": f"{accuracy:.0%}",
            },
        ]
    )

    table_data = []
    for entry in history:
        selected = entry.get("selected_option")
        correct = entry.get("correct_option")
        selected_label = selected["labels"].get(language) if selected else "-"
        correct_label = correct["labels"].get(language) if correct else "-"
        result_label = t("result_correct", language) if entry.get("is_correct") else t("result_incorrect", language)
        table_data.append(
            {
                t("review_table_header_image", language): entry.get("image"),
                t("review_table_header_selected", language): selected_label,
                t("review_table_header_correct", language): correct_label,
                t("review_table_header_result", language): result_label,
            }
        )

    st.table(table_data)

    if st.button(t("restart_round", language)):
        state.reset(language=language)
        st.rerun()


def build_answer_label(question: Dict[str, object], language: str) -> str:
    correct_option = next((opt for opt in question["options"] if opt["id"] == question["correct_id"]), None)
    if not correct_option:
        return ""
    return correct_option["labels"].get(language) or correct_option["labels"].get(LANG_EN, "")


if __name__ == "__main__":
    main()
