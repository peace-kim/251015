from __future__ import annotations

from typing import Dict

LANG_KO = "ko"
LANG_EN = "en"

LANG_CHOICES = [
    (LANG_KO, "한국어"),
    (LANG_EN, "English"),
]

STRINGS: Dict[str, Dict[str, str]] = {
    LANG_KO: {
        "app_title": "자동차 이미지 퀴즈",
        "sidebar_language": "언어 선택",
        "sidebar_new_game": "새 게임",
        "sidebar_round_info": "한 라운드는 10문제입니다.",
        "start_instructions": "이미지를 보고 정확한 제조사/모델/연식을 맞춰보세요.",
        "progress_label": "{current} / {total} 문제",
        "score_label": "정답 {score}개",
        "score_metric_label": "정답",
        "status_progress_label": "문제 진행",
        "status_correct_label": "정답 수",
        "status_accuracy_label": "정답률",
        "answer_prompt": "정답을 선택하세요:",
        "correct_feedback": "정답입니다!",
        "incorrect_feedback": "틀렸습니다. 정답:",
        "next_question": "다음 문제",
        "round_complete_title": "라운드 완료!",
        "round_complete_score": "최종 점수: {score} / {total}",
        "round_complete_accuracy": "정답률: {accuracy:.0%}",
        "review_table_header_image": "이미지",
        "review_table_header_selected": "내 답",
        "review_table_header_correct": "정답",
        "review_table_header_result": "결과",
        "result_correct": "O",
        "result_incorrect": "X",
        "restart_round": "다시 시작",
        "manifest_missing": "manifest.json이 없습니다. 먼저 `python -m scripts.build_manifest`를 실행하세요.",
        "not_enough_questions": "문제를 생성하기 위한 충분한 데이터가 없습니다.",
        "option_index_prefix": "{index}. {label}",
    },
    LANG_EN: {
        "app_title": "Car Image Quiz",
        "sidebar_language": "Language",
        "sidebar_new_game": "New Game",
        "sidebar_round_info": "Each round has 10 questions.",
        "start_instructions": "Look at the image and guess the exact make, model, and year.",
        "progress_label": "{current} / {total} questions",
        "score_label": "{score} correct",
        "score_metric_label": "Score",
        "status_progress_label": "Progress",
        "status_correct_label": "Correct Answers",
        "status_accuracy_label": "Accuracy",
        "answer_prompt": "Choose the correct answer:",
        "correct_feedback": "Correct!",
        "incorrect_feedback": "Incorrect. Correct answer:",
        "next_question": "Next Question",
        "round_complete_title": "Round Complete!",
        "round_complete_score": "Final Score: {score} / {total}",
        "round_complete_accuracy": "Accuracy: {accuracy:.0%}",
        "review_table_header_image": "Image",
        "review_table_header_selected": "Your Answer",
        "review_table_header_correct": "Correct Answer",
        "review_table_header_result": "Result",
        "result_correct": "Correct",
        "result_incorrect": "Incorrect",
        "restart_round": "Restart",
        "manifest_missing": "Missing manifest.json. Please run `python -m scripts.build_manifest` first.",
        "not_enough_questions": "Not enough data available to generate questions.",
        "option_index_prefix": "{index}. {label}",
    },
}


def t(key: str, lang: str) -> str:
    language_dict = STRINGS.get(lang, STRINGS[LANG_EN])
    fallback_dict = STRINGS[LANG_EN]
    return language_dict.get(key) or fallback_dict.get(key, key)


def format_answer(make_labels: Dict[str, str], model_labels: Dict[str, str], year: int, lang: str) -> str:
    label_key = "label_ko" if lang == LANG_KO else "label_en"
    make_label = make_labels.get(label_key) or make_labels.get("label_en")
    model_label = model_labels.get(label_key) or model_labels.get("label_en")
    return f"{make_label} {model_label} {year}"


def language_display(lang: str) -> str:
    for code, label in LANG_CHOICES:
        if code == lang:
            return label
    return lang
