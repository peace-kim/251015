# Car Picker Quiz App Design (Streamlit)

## 1. Goals
- Randomly select a car photo from `car_picker/data`, show it at large scale, and ask the player to match manufacturer, model, and year.
- Offer exactly 10 answer choices per question; the round ends after 10 questions with a score summary.
- Require exact matches (`make`, `model`, `year`) to count as correct.
- Default UI language in Korean with a toggle that switches labels, messages, and answer formatting to English on demand.
- Build the experience as a single Streamlit app so the quiz can run locally without extra servers.

## 2. High-Level Architecture
```
car_picker/
├── data/                  # Existing images (multiple folders/subfolders OK)
├── DESIGN.md              # This design doc
├── manifest.json          # Generated metadata for all quizable images
├── scripts/
│   └── build_manifest.py  # Parses filenames into structured metadata
└── streamlit_app/
    ├── __init__.py
    ├── state.py           # Session state helpers (score, progress, settings)
    ├── i18n.py            # Language resources + toggle logic
    ├── question_bank.py   # Question generation utilities
    └── app.py             # Streamlit entrypoint: UI + game flow
```

### Responsibility Split
- `scripts/build_manifest.py`: Reads every image filename, parses metadata, stores consistent records in `manifest.json`.
- `streamlit_app/question_bank.py`: Loads the manifest, caches helper indexes, and produces question payloads with 1 correct option + 9 distractors.
- `streamlit_app/state.py`: Wraps Streamlit session state to track the round (current question, score, selected language, answered flags).
- `streamlit_app/i18n.py`: Holds translated strings and label formatting helpers so the UI can switch languages instantly.
- `streamlit_app/app.py`: Implements the Streamlit pages (home, quiz, results) and coordinates state, questions, and rendering.

## 3. Data Parsing Strategy

### Filename Pattern
Examples supplied:
1. `Acura_ILX_2013_28_16_110_15_4_70_55_179_39_FWD_5_4_4dr_onJ`
2. `Chevrolet_TrailBlazer_2008_27_17_280_42_6_74_72_nan_14_RWD_5_4_SUV_SJL`
3. `Chevrolet_Traverse_2014_32_17_280_36_6_78_69_203_16_AWD_8_4_SUV_LiD`
4. `Chevrolet_Traverse_2019_53_20_310_36_6_78_70_204_17_AWD_7_4_SUV_TmD`
5. `Chrysler_300_2015_40_19_290_36_6_75_59_198_18_AWD_5_4_4dr_wzF`

Observations (per the GitHub scraper README):
- Fields are delimited by underscores `_`.
- Ordering: `Make_Model_Year_...` followed by numeric attributes (MPG, HP, dimensions), drivetrain, doors, body style, and a short hash suffix.
- `Make` and `Model` segments can themselves contain camel-cased components (e.g., `TrailBlazer`) that should be normalized for display.
- The tail segments beyond `Year` are optional for gameplay; we only require `make`, `model`, and `year`.

### Parsing Rules
1. Strip file extension (keep parent folder path relative to `car_picker`).
2. Split on `_`.
3. `tokens[0]` → raw make. `tokens[1]` and subsequent tokens until the first 4-digit year become the model segments.
4. Year detection: first token matching regex `^[1-2]\\d{3}$` within 1980–2030 (inclusive).
5. Model: join collected model tokens with spaces (e.g., `TrailBlazer`, `Model S`). Provide both display text and a normalized key (lowercase, hyphenated) for comparisons.
6. Collect remaining tokens into optional metadata fields for future use (body style, driven wheels, etc.) but they are not required for answering.
7. Cancel inclusion when any critical field is missing; log skipped filenames in a report output from `build_manifest.py`.
8. Deduplicate by the tuple `(make_key, model_key, year)`; keep the first occurrence but store every file path in the record so distractor logic can choose alternate photos for the same answer down the line if needed.

### Manifest Record Format
```
{
  "id": "<uuid or stable hash>",
  "file": "data/<relative/path>.jpg",
  "make": {"key": "acura", "label_ko": "아큐라", "label_en": "Acura"},
  "model": {"key": "ilx", "label_ko": "ILX", "label_en": "ILX"},
  "year": 2013,
  "meta": {
    "body_style": "4dr",
    "drivetrain": "FWD",
    "...": "..."
  }
}
```
`label_ko` is derived via a small mapping table for common manufacturers and body styles; default to capitalized English when a translation is absent.

## 4. Question Generation

1. Load and cache manifest once per Streamlit session. Optionally use `@st.cache_data`.
2. Filter out entries missing mandatory assets (file not found, unreadable).
3. For each new question (10 per round):
   - Randomly choose a correct record, avoiding repeats within the current round.
   - Gather distractor candidates:
     - Primary set: same make, different model, same or nearby years (±2).
     - Secondary set: same model, different year within ±5.
     - Fallback: random other makes.
   - If insufficient pool arises in any category, relax constraints gradually until 9 unique distractors exist.
   - Assemble 10 options with stable IDs (record IDs) and language-aware labels:
     - Korean default: `"{make_ko} {model_ko} {year}"`.
     - English toggle: `"{make_en} {model_en} {year}"`.
   - Shuffle the options before returning to the UI.

4. Deliver the payload structure:
```
{
  "image": "data/<relative/path>.jpg",
  "options": [
    {"id": "...", "label": "..."},
    ...
  ],
  "correct_id": "...",
  "make": "...",
  "model": "...",
  "year": 2019
}
```

## 5. Streamlit UI Flow

### UI Sections
- **Sidebar**: Language toggle (default `한국어`), round length info, and a “새 게임” button that resets session state.
- **Main Panel**:
  - Question header with progress (e.g., `5 / 10 문제`, `정답: 3`).
  - Car image rendered with `st.image`, `use_column_width=True`.
  - Answer grid using `st.columns`/`st.button` combinations to show 10 choices in two rows.
  - Feedback banner:
    - Correct → green success message (language-specific).
    - Incorrect → red warning plus the right answer.
  - “다음 문제 / Next Question” button appears after an answer is submitted.
- **Round Summary** (after Q10):
  - Score display: total correct out of 10 with percentage.
  - Table of questions → user answer → correct answer for review.
  - Button to restart with the same settings.

### i18n Implementation
- `i18n.py` exposes:
  - `LANGS = ["ko", "en"]`
  - A dictionary of UI strings keyed by IDs.
  - Helper `translate(label_id, lang)` and formatters for combos.
- Language selection stored in session state; toggled via `st.radio`.
- All text passes through the translator so adding more languages later is simple.

### Accessibility
- Provide alt text for images derived from the correct answer (language-aware).
- Use consistent button widths; label options with numeric prefixes (`1.`, `2.`...) for clarity.
- Optional: show keyboard instructions for quick selection using `streamlit-shortcuts` (future enhancement).

## 6. Scoring and Session State
- `state.py` maintains:
  - `questions_answered` list storing dictionaries with `question_id`, `selected_id`, `correct_id`, `was_correct`.
  - `current_question` payload.
  - `language` preference.
- On answer click:
  - Lock choices to prevent multiple submissions.
  - Increment score if matches `correct_id`.
- After 10 questions:
  - Show summary page and a button to reset the session for a new round.

## 7. Error Handling and Logging
- `build_manifest.py` prints a summary report:
  - `total_files`, `parsed_ok`, `skipped_missing_year`, `skipped_unknown_make`, etc.
  - Generates `scripts/manifest_report.json` for troubleshooting (optional).
- Streamlit app:
  - If manifest missing or empty, show an error panel with instructions to run the builder.
  - If an image fails to load, present a fallback message and skip to the next question.

## 8. Testing Strategy
- **Unit Tests** (optional but recommended):
  - `tests/test_parsing.py`: feed sample filenames (provided + edge cases) to ensure correct make/model/year extraction.
  - `tests/test_question_bank.py`: verify 10 unique options, correct ID presence, and bilingual label rendering.
- **Manual Verification**:
  - Run Streamlit app, confirm language toggle, ensure 10-question round operates as expected.
  - Spot-check tricky makes/models (multi-word names) to confirm label formatting.

## 9. Future Enhancements
- Add difficulty settings (e.g., showing hints or accepting near-year answers).
- Integrate body-style filters or categories.
- Persist results (per-user stats) via a lightweight local database.
- Optionally package as a standalone executable using Streamlit’s community tools.

## 10. Execution Guide

### 10.1. Environment Setup
```
python -m venv .venv
.venv\Scripts\Activate
pip install --upgrade pip
pip install streamlit pydantic
```
Add any parsing helpers once the manifest script is implemented (e.g., `python-slugify` if desired).

### 10.2. Generate the Manifest
```
python -m scripts.build_manifest
```
Produces `manifest.json` at the project root (re-run whenever new images arrive).

### 10.3. Launch the Streamlit App
```
streamlit run streamlit_app/app.py
```
Streamlit will open a browser tab. Use the sidebar toggle to switch between Korean and English.

### 10.4. Resetting the Game
- Press the “새 게임 / New Game” button or stop/start Streamlit to reset the session.

## 11. Next Steps Checklist
1. Implement `scripts/build_manifest.py` following the parsing strategy.
2. Create the `streamlit_app` package and wire `app.py` to load the manifest and display the quiz flow.
3. Populate `i18n.py` with Korean/English strings for all UI text.
4. Verify the quiz end-to-end with at least a dozen sample runs.

Once this scaffold is in place, reach out for code reviews or additional feature planning.

