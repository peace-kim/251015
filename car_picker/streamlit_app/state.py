from __future__ import annotations

from copy import deepcopy
from typing import Dict, List, Optional, Set

import streamlit as st

ROUND_LENGTH = 10
STATE_KEY = "quiz_state"


def _default_state(language: str = "ko") -> Dict[str, object]:
    return {
        "language": language,
        "round_length": ROUND_LENGTH,
        "score": 0,
        "history": [],
        "used_record_ids": set(),
        "current_question": None,
        "round_over": False,
    }


def ensure_state() -> Dict[str, object]:
    if STATE_KEY not in st.session_state:
        st.session_state[STATE_KEY] = _default_state()
    else:
        # Convert legacy set representations back into mutable sets after Streamlit rehydration.
        used_ids = st.session_state[STATE_KEY].get("used_record_ids")
        if isinstance(used_ids, list):
            st.session_state[STATE_KEY]["used_record_ids"] = set(used_ids)
    return st.session_state[STATE_KEY]


def reset(language: Optional[str] = None) -> None:
    state = ensure_state()
    lang = language or state.get("language", "ko")
    st.session_state[STATE_KEY] = _default_state(lang)


def get_language() -> str:
    return ensure_state().get("language", "ko")


def set_language(language: str) -> None:
    state = ensure_state()
    state["language"] = language


def set_current_question(question: Dict[str, object]) -> None:
    state = ensure_state()
    copied = deepcopy(question)
    copied["selected_id"] = None
    copied["is_correct"] = None
    state["current_question"] = copied
    used_ids: Set[str] = state["used_record_ids"]
    used_ids.add(question["correct_id"])


def get_current_question() -> Optional[Dict[str, object]]:
    return ensure_state().get("current_question")


def record_answer(option_id: str) -> None:
    state = ensure_state()
    question = state.get("current_question")
    if not question or question.get("selected_id") is not None:
        return

    question["selected_id"] = option_id
    question["is_correct"] = option_id == question["correct_id"]

    selected_option = next((opt for opt in question["options"] if opt["id"] == option_id), None)
    correct_option = next((opt for opt in question["options"] if opt["id"] == question["correct_id"]), None)

    state["history"].append(
        {
            "question_id": question["correct_id"],
            "image": question["image"],
            "options": deepcopy(question["options"]),
            "selected_id": option_id,
            "selected_option": deepcopy(selected_option) if selected_option else None,
            "correct_option": deepcopy(correct_option) if correct_option else None,
            "is_correct": question["is_correct"],
            "meta": {
                "make_key": question.get("make_key"),
                "model_key": question.get("model_key"),
                "year": question.get("year"),
            },
        }
    )

    if question["is_correct"]:
        state["score"] += 1

    if len(state["history"]) >= state.get("round_length", ROUND_LENGTH):
        state["round_over"] = True


def advance_question() -> None:
    state = ensure_state()
    if state.get("round_over"):
        return
    state["current_question"] = None


def get_used_record_ids() -> Set[str]:
    return set(ensure_state().get("used_record_ids", set()))


def get_score() -> int:
    return ensure_state().get("score", 0)


def get_history() -> List[Dict[str, object]]:
    return ensure_state().get("history", [])


def is_round_over() -> bool:
    return bool(ensure_state().get("round_over"))
