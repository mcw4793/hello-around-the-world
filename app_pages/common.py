
import json
import hashlib
import random
from pathlib import Path

import streamlit as st


# --------------------------------------------------
# Data
# --------------------------------------------------

ROOT = Path(__file__).resolve().parents[1]

DATA = json.loads(
    (ROOT / "data" / "content.json").read_text(encoding="utf-8")
)

WORDS = DATA["words"]
SCENES = DATA["scenes"]
READING_QUESTIONS = DATA["readingQuestions"]
THIRD_QUESTIONS = DATA["thirdPersonQuestions"]
IMPERATIVE_QUESTIONS = DATA["imperativeQuestions"]

DEFAULT_PROGRESS = {
    "meaning": 0,
    "spelling": 0,
    "reading": 0,
    "third": 0,
    "imperative": 0,
    "scenes": []
}

QUIZ_NAMES = {
    "meaning": "Meaning Test",
    "spelling": "Spelling Test",
    "reading": "Reading Quiz",
    "third": "Third-Person Singular Quiz",
    "imperative": "Imperatives & Let's Quiz"
}


# --------------------------------------------------
# CSS and initial settings
# --------------------------------------------------

def inject_css():
    css = (ROOT / "styles" / "style.css").read_text(
        encoding="utf-8"
    )
    st.markdown(
        f"<style>{css}</style>",
        unsafe_allow_html=True
    )


def init_state():
    if "progress" not in st.session_state:
        st.session_state.progress = DEFAULT_PROGRESS.copy()

    if "guests" not in st.session_state:
        st.session_state.guests = []

    if "accent" not in st.session_state:
        st.session_state.accent = "en-US"

    if "speed" not in st.session_state:
        st.session_state.speed = 0.9


# --------------------------------------------------
# Learning progress
# --------------------------------------------------

def progress_percent(value):
    return max(0, min(100, round(float(value or 0))))


def get_progress():
    p = st.session_state.progress

    vocabulary = progress_percent(
        (p["meaning"] + p["spelling"]) / 2
    )

    reading = progress_percent(
        (len(p["scenes"]) / 6 * 100 + p["reading"]) / 2
    )

    grammar = progress_percent(
        (p["third"] + p["imperative"]) / 2
    )

    total = progress_percent(
        (vocabulary + reading + grammar) / 3
    )

    return {
        "vocabulary": vocabulary,
        "reading": reading,
        "grammar": grammar,
        "total": total
    }


def progress_bar(value):
    st.progress(progress_percent(value) / 100)


# --------------------------------------------------
# Audio
# --------------------------------------------------

def audio(text, label="🔊 듣기"):
    text = str(text)

    file_hash = hashlib.sha256(
        text.encode("utf-8")
    ).hexdigest()

    audio_path = ROOT / "audio" / f"{file_hash}.mp3"

    if audio_path.exists():
        st.caption(label)
        st.audio(
            audio_path.read_bytes(),
            format="audio/mp3"
        )
    else:
        st.warning(
            f"음성 파일을 찾을 수 없어요: {text}"
        )


# --------------------------------------------------
# Supabase progress and learning records
# --------------------------------------------------

def save_progress():
    client = st.session_state.get("supabase")
    user = st.session_state.get("user")

    if not (client and user):
        return

    try:
        client.table("user_progress").upsert({
            "user_id": user.id,
            "progress": st.session_state.progress
        }).execute()

    except Exception as exc:
        st.warning(f"진도 저장에 실패했어요: {exc}")


def load_cloud_data():
    client = st.session_state.get("supabase")
    user = st.session_state.get("user")

    if not (client and user):
        return

    try:
        result = (
            client.table("user_progress")
            .select("progress")
            .eq("user_id", user.id)
            .maybe_single()
            .execute()
        )

        if result.data and result.data.get("progress"):
            st.session_state.progress = result.data["progress"]

    except Exception as exc:
        st.warning(f"저장된 진도를 불러오지 못했어요: {exc}")


def log_activity(
    activity_name,
    event_type="activity",
    score=None,
    max_score=None,
    details=None
):
    """
    학생의 학습 활동을 learning_records 테이블에 저장합니다.

    event_type:
    - activity
    - quiz
    - completion
    """

    client = st.session_state.get("supabase")
    user = st.session_state.get("user")

    if not (client and user):
        return False

    if event_type not in ["activity", "quiz", "completion"]:
        return False

    try:
        record = {
            "user_id": user.id,
            "activity_name": str(activity_name),
            "event_type": event_type,
            "details": details or {}
        }

        if score is not None:
            record["score"] = score

        if max_score is not None:
            record["max_score"] = max_score

        client.table("learning_records").insert(
            record
        ).execute()

        return True

    except Exception as exc:
        st.warning(f"학습 기록 저장에 실패했어요: {exc}")
        return False


# --------------------------------------------------
# Page title
# --------------------------------------------------

def set_page_title(title, subtitle=None):
    st.title(title)

    if subtitle:
        st.caption(subtitle)


# --------------------------------------------------
# Quiz question generation
# --------------------------------------------------

def quiz_questions(mode):
    if mode == "meaning":
        result = []

        for word in WORDS:
            distractors = [
                x["meaning"]
                for x in WORDS
                if x["word"] != word["word"]
            ]

            options = random.sample(distractors, 3) + [
                word["meaning"]
            ]

            random.shuffle(options)

            result.append({
                "type": "choice",
                "question": word["word"],
                "audio": word["word"],
                "options": options,
                "answer": word["meaning"],
                "hint": "",
                "explanation": (
                    f'{word["word"]}: {word["meaning"]} '
                    f'— {word["translation"]}'
                )
            })

        random.shuffle(result)
        return result

    if mode == "spelling":
        result = [{
            "type": "typing",
            "question": "발음을 듣고 영어 단어를 입력하세요.",
            "audio": w["word"],
            "answer": w["word"],
            "hint": f'뜻: {w["meaning"]} / 첫 글자: {w["word"][0]}',
            "explanation": f'{w["word"]}: {w["meaning"]}'
        } for w in WORDS]

        random.shuffle(result)
        return result

    if mode == "reading":
        return READING_QUESTIONS.copy()

    if mode == "third":
        return THIRD_QUESTIONS.copy()

    if mode == "imperative":
        return IMPERATIVE_QUESTIONS.copy()

    return []


# --------------------------------------------------
# Start quiz
# --------------------------------------------------

def start_quiz(mode, questions=None, review=False):
    qs = [
        dict(q)
        for q in (
            questions
            if questions is not None
            else quiz_questions(mode)
        )
    ]

    random.shuffle(qs)

    for q in qs:
        if q.get("options"):
            q["options"] = list(q["options"])
            random.shuffle(q["options"])

        if q.get("tokens"):
            q["tokens"] = list(q["tokens"])
            random.shuffle(q["tokens"])

    st.session_state.quiz = {
        "mode": mode,
        "questions": qs,
        "index": 0,
        "attempts": 0,
        "score": 0,
        "first_correct": 0,
        "wrong": [],
        "answered": False,
        "review": review,
        "feedback": None,
        "chosen": [],
        "selected_option": None,
        "finished": False
    }


def normalize(value):
    return " ".join(
        str(value)
        .strip()
        .lower()
        .replace("’", "'")
        .replace("‘", "'")
        .split()
    )


# --------------------------------------------------
# Answer button styling
# --------------------------------------------------

def style_answer_button(key, color):
    st.markdown(
        f"""
        <style>
        .st-key-{key} button {{
            background-color: {color} !important;
            color: white !important;
            border: 1px solid {color} !important;
        }}
        .st-key-{key} button:hover {{
            background-color: {color} !important;
            color: white !important;
            border: 1px solid {color} !important;
        }}
        .st-key-{key} button:disabled {{
            opacity: 1 !important;
            color: white !important;
        }}
        </style>
        """,
        unsafe_allow_html=True
    )


# --------------------------------------------------
# Quiz interface
# --------------------------------------------------

def quiz_ui():
    qz = st.session_state.get("quiz")

    if not qz or qz.get("finished"):
        return False

    if qz["index"] >= len(qz["questions"]):
        return False

    q = qz["questions"][qz["index"]]

    st.markdown(
        f'### {QUIZ_NAMES.get(qz["mode"], "Quiz")} '
        f'{"· Review" if qz["review"] else ""}'
    )

    st.caption(
        f'{qz["index"] + 1} / {len(qz["questions"])}'
    )

    st.progress(
        qz["index"] / max(1, len(qz["questions"]))
    )

    st.markdown(
        f'<div class="question">{q["question"]}</div>',
        unsafe_allow_html=True
    )

    if q.get("audio"):
        audio(q["audio"], "🔊 발음 듣기")

    answer = None

    # Multiple-choice questions
    if q["type"] == "choice":
        for i, option in enumerate(q["options"]):
            button_key = f'choice_{qz["index"]}_{i}'

            if (
                qz["answered"]
                and normalize(option) == normalize(q["answer"])
            ):
                button_color = "#198754"

            elif (
                qz["answered"]
                and qz.get("selected_option") is not None
                and normalize(option) == normalize(qz["selected_option"])
            ):
                button_color = "#dc3545"

            elif (
                qz.get("selected_option") is not None
                and qz["attempts"] == 1
                and normalize(option) == normalize(qz["selected_option"])
            ):
                button_color = "#dc3545"

            else:
                button_color = "#3975dc"

            style_answer_button(button_key, button_color)

            if st.button(
                option,
                key=button_key,
                use_container_width=True,
                disabled=qz["answered"]
            ):
                answer = option

    # Typing questions
    elif not qz["answered"] and q["type"] == "typing":
        with st.form(f'answer_form_{qz["index"]}'):
            typed = st.text_input(
                "정답 입력",
                key=f'typed_{qz["index"]}'
            )

            submitted = st.form_submit_button("정답 확인")

        if submitted:
            answer = typed

    # Sentence-order questions
    elif not qz["answered"] and q["type"] == "order":
        st.caption("단어를 올바른 순서로 배열하세요.")

        tokens = q["tokens"]

        if (
            "order_value" not in st.session_state
            or st.session_state.get("order_q") != qz["index"]
        ):
            st.session_state.order_value = []
            st.session_state.order_q = qz["index"]

        remaining = [
            f"{i}: {t}"
            for i, t in enumerate(tokens)
            if i not in st.session_state.order_value
        ]

        chosen = st.multiselect(
            "단어 선택",
            remaining,
            key=f"order_select_{qz['index']}"
        )

        selected_indices = [
            int(x.split(":", 1)[0])
            for x in chosen
        ]

        if st.button(
            "선택한 단어로 답안 만들기",
            key=f"build_{qz['index']}"
        ):
            st.session_state.order_value = selected_indices
            st.rerun()

        if st.session_state.order_value:
            st.write(
                " ".join(
                    tokens[i]
                    for i in st.session_state.order_value
                )
            )

        if st.button(
            "배열한 문장 확인",
            key=f"check_order_{qz['index']}"
        ):
            answer = " ".join(
                tokens[i]
                for i in st.session_state.order_value
            )

    # Answer checking
    if answer is not None:
        qz["attempts"] += 1
        qz["selected_option"] = answer

        if normalize(answer) == normalize(q["answer"]):
            qz["score"] += 1

            if qz["attempts"] == 1:
                qz["first_correct"] += 1

            qz["feedback"] = ("good", "Good job!")
            qz["answered"] = True

        elif qz["attempts"] == 1:
            if q not in qz["wrong"]:
                qz["wrong"].append(q)

            qz["feedback"] = ("retry", "Try again!")

        else:
            if q not in qz["wrong"]:
                qz["wrong"].append(q)

            qz["feedback"] = (
                "bad",
                f'정답: {q["answer"]}'
            )

            qz["answered"] = True

        st.rerun()

    # Feedback
    if qz.get("feedback"):
        kind, message = qz["feedback"]

        if kind == "good":
            st.success("Good job!")

        elif kind == "retry":
            st.warning("Try again!")

        elif kind == "bad":
            st.error(message)
            st.write(q["explanation"])

    # Next question
    if qz["answered"]:
        if st.button(
            "다음 문제 →"
            if qz["index"] < len(qz["questions"]) - 1
            else "결과 보기",
            type="primary"
        ):
            qz["index"] += 1
            qz["attempts"] = 0
            qz["answered"] = False
            qz["feedback"] = None
            qz["selected_option"] = None

            if qz["index"] >= len(qz["questions"]):
                finish_quiz()

            st.rerun()

    if st.button("퀴즈 나가기"):
        st.session_state.quiz = None
        st.rerun()

    return True


# --------------------------------------------------
# Finish quiz and save results
# --------------------------------------------------

def finish_quiz():
    qz = st.session_state.quiz

    # 중복 저장 방지
    if qz.get("finished"):
        return

    total = len(qz["questions"])

    accuracy = (
        round(qz["score"] / total * 100)
        if total else 0
    )

    if not qz["review"]:
        mode = qz["mode"]

        # Update the highest progress score
        st.session_state.progress[mode] = max(
            st.session_state.progress.get(mode, 0),
            accuracy
        )

        save_progress()

        # Save quiz result to learning_records
        log_activity(
            activity_name=QUIZ_NAMES.get(mode, mode),
            event_type="quiz",
            score=qz["score"],
            max_score=total,
            details={
                "accuracy": accuracy,
                "first_try_correct": qz["first_correct"],
                "wrong_questions": len(qz["wrong"]),
                "mode": mode
            }
        )

    qz["finished"] = True


# --------------------------------------------------
# Quiz results
# --------------------------------------------------

def quiz_results():
    qz = st.session_state.get("quiz")

    if not qz or not qz.get("finished"):
        return

    total = len(qz["questions"])

    accuracy = (
        round(qz["score"] / total * 100)
        if total else 0
    )

    st.markdown("---")

    st.markdown(
        f'<div class="card center">'
        f'<div class="big-icon">'
        f'{"🏆" if accuracy == 100 else "🌟"}'
        f'</div>'
        f'<h2>Quiz Complete!</h2>'
        f'<div class="score">{accuracy}%</div>'
        f'<p>최종 정답: {qz["score"]} / {total}</p>'
        f'<p>첫 시도 정답: {qz["first_correct"]} / {total}</p>'
        f'<p>복습할 문제: {len(qz["wrong"])}개</p>'
        f'</div>',
        unsafe_allow_html=True
    )

    if qz["wrong"]:
        with st.expander("📝 My Review Notes", expanded=True):
            for i, item in enumerate(qz["wrong"], 1):
                st.markdown(
                    f'**{i}. {item["question"]}**'
                )

                st.write(
                    f'정답: {item["answer"]}'
                )

                st.caption(item["explanation"])

        if st.button("🔁 오답 다시 풀기", type="primary"):
            start_quiz(
                qz["mode"],
                qz["wrong"],
                review=True
            )
            st.rerun()

    if st.button("전체 다시 풀기"):
        start_quiz(qz["mode"])
        st.rerun()

    if st.button("결과 닫기"):
        st.session_state.quiz = None
        st.rerun()
