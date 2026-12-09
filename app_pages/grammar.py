
import io

import streamlit as st
from gtts import gTTS

from app_pages.common import (
    set_page_title,
    start_quiz,
    quiz_ui,
    quiz_results,
    log_activity
)


set_page_title("✏️ Grammar", "Discover grammar in the story!")


# --------------------------------
# 진행 중인 Grammar Quiz 표시
# --------------------------------

if (
    st.session_state.get("quiz")
    and st.session_state.quiz["mode"] in ("third", "imperative")
):
    quiz_ui()
    quiz_results()
    st.stop()


# --------------------------------
# Text-to-Speech
# --------------------------------

@st.cache_data(show_spinner=False)
def text_to_mp3(text: str) -> bytes:
    clean_text = text.replace("’", "'")

    mp3_fp = io.BytesIO()

    gTTS(
        text=clean_text,
        lang="en",
        slow=False
    ).write_to_fp(mp3_fp)

    mp3_fp.seek(0)

    return mp3_fp.read()


def play_audio(text: str):
    try:
        audio_data = text_to_mp3(text)

        if audio_data:
            st.audio(
                audio_data,
                format="audio/mp3"
            )
        else:
            st.caption("Audio is currently unavailable.")

    except Exception:
        st.caption(
            "⚠️ 음성을 불러오지 못했어요. "
            "잠시 후 다시 시도해 주세요."
        )


# --------------------------------
# Tabs
# --------------------------------

lesson, third, imperative = st.tabs([
    "📘 Grammar Lesson",
    "✍️ 3인칭 단수 Quiz",
    "🧩 명령문 Quiz"
])


# --------------------------------
# Grammar Lesson
# --------------------------------

with lesson:

    with st.container(border=True):

        st.caption("Grammar Point 1")

        st.subheader("일반동사의 3인칭 단수 현재형")

        st.markdown(
            '<div class="example">'
            'In the USA, people <b>shake</b> hands.<br>'
            'Ethan <b>shakes</b> Hajun’s hand.<br>'
            'Chloé <b>touches</b> her cheek to his cheek.<br>'
            'Ploy <b>puts</b> her hands together.'
            '</div>',
            unsafe_allow_html=True
        )

        st.markdown(
            '<div class="rule">'
            '주어가 3인칭 단수(he, she, it, Ethan 등)이고 '
            '현재의 행동이나 사실을 나타낼 때 일반동사에 '
            '<b>-s 또는 -es</b>를 붙여요.'
            '</div>',
            unsafe_allow_html=True
        )

        st.table([
            {
                "규칙": "대부분 + -s",
                "예시": "bow → bows / shake → shakes"
            },
            {
                "규칙": "-s, -sh, -ch, -x 등 + -es",
                "예시": "touch → touches / wash → washes"
            },
            {
                "규칙": "일부 -o로 끝나는 동사 + -es",
                "예시": "go → goes / do → does"
            },
            {
                "규칙": "자음 + y → y를 i로 + -es",
                "예시": "study → studies"
            },
            {
                "규칙": "불규칙",
                "예시": "have → has"
            }
        ])

        st.markdown("**Compare**")

        st.write(
            "I bow. / We bow. / They bow. / He bows. / She bows."
        )

        st.caption(
            "모음 + y로 끝나는 동사는 -s만 붙여요. (play → plays)"
        )


    with st.container(border=True):

        st.caption("Grammar Point 2")

        st.subheader("명령문과 Let’s")

        st.markdown(
            '<div class="example">'
            '<b>Don’t worry!</b><br>'
            '<b>Let me show</b> you the hongi.<br>'
            '<b>Let’s try</b> it.'
            '</div>',
            unsafe_allow_html=True
        )

        st.markdown(
            '<div class="rule">'
            '명령문은 주어 you를 보통 생략하고 동사원형으로 시작해요. '
            'Let’s는 함께 행동하자고 제안하는 표현이에요.'
            '</div>',
            unsafe_allow_html=True
        )

        st.table([
            {
                "형태": "동사원형 ~",
                "뜻": "~해라",
                "예시": "Look at me."
            },
            {
                "형태": "Don’t + 동사원형",
                "뜻": "~하지 마라",
                "예시": "Don’t worry."
            },
            {
                "형태": "Let me + 동사원형",
                "뜻": "내가 ~할게",
                "예시": "Let me show you."
            },
            {
                "형태": "Let’s + 동사원형",
                "뜻": "함께 ~하자",
                "예시": "Let’s try it!"
            }
        ])

        st.markdown("**🔊 Listen and Repeat**")

        sentences = [
            "Look at me.",
            "Don’t worry.",
            "Let me show you.",
            "Let’s try it!"
        ]

        for sentence in sentences:

            col1, col2 = st.columns(
                [1.2, 2.8],
                vertical_alignment="center"
            )

            with col1:
                st.write(f"🔊 {sentence}")

            with col2:
                play_audio(sentence)


    # 학생이 직접 완료 버튼을 눌렀을 때만 활동 기록
    if st.button(
        "✓ Complete Grammar Lesson",
        type="primary",
        key="complete_grammar_lesson"
    ):

        log_activity(
            activity_name="Grammar Lesson",
            event_type="completion",
            details={
                "lesson_topics": [
                    "Third-Person Singular Present",
                    "Imperatives and Let's"
                ]
            }
        )

        st.success("Grammar lesson completed!")


# --------------------------------
# Third-Person Singular Quiz
# --------------------------------

with third:

    st.markdown(
        '<div class="card center">'
        '<div class="big-icon">✍️</div>'
        '<h3>Third-Person Singular Quiz</h3>'
        '<p>주어에 알맞은 동사의 형태를 빈칸에 입력하세요.</p>'
        '<p>총 10문제</p>'
        '</div>',
        unsafe_allow_html=True
    )

    if st.button(
        "Start 3인칭 단수 Quiz",
        type="primary",
        key="start_third_quiz"
    ):

        start_quiz("third")
        st.rerun()


# --------------------------------
# Imperatives Quiz
# --------------------------------

with imperative:

    st.markdown(
        '<div class="card center">'
        '<div class="big-icon">🧩</div>'
        '<h3>Imperatives & Let’s Quiz</h3>'
        '<p>알맞은 표현을 선택하거나 단어를 올바른 순서로 배열하세요.</p>'
        '<p>총 8문제</p>'
        '</div>',
        unsafe_allow_html=True
    )

    if st.button(
        "Start Imperatives Quiz",
        type="primary",
        key="start_imperative_quiz"
    ):

        start_quiz("imperative")
        st.rerun()
