
import streamlit as st

from app_pages.common import (
    SCENES,
    READING_QUESTIONS,
    set_page_title,
    audio,
    start_quiz,
    quiz_ui,
    quiz_results,
    save_progress,
    log_activity
)


set_page_title("🌍 Reading", "Hello Around the World")


# --------------------------------
# 진행 중인 Reading Quiz 표시
# --------------------------------

if (
    st.session_state.get("quiz")
    and st.session_state.quiz["mode"] == "reading"
):
    quiz_ui()
    quiz_results()
    st.stop()


tab_story, tab_quiz = st.tabs(
    ["📖 Read the Story", "🎯 Reading Quiz"]
)


# --------------------------------
# Story Tab
# --------------------------------

with tab_story:

    idx = st.selectbox(
        "장면 선택",
        range(6),
        format_func=lambda i: (
            f'{SCENES[i]["flag"]} Scene {i+1} · '
            f'{SCENES[i]["title"]}'
        ),
        key="scene_select"
    )

    scene = SCENES[idx]

    progress = st.session_state.progress

    st.caption(
        f'Scene {idx+1} / 6 · '
        f'{len(progress["scenes"])}/6 학습 완료'
    )

    st.progress(
        len(progress["scenes"]) / 6
    )

    st.subheader(
        f'{scene["flag"]} {scene["title"]}'
    )

    st.write(scene["country"])

    st.markdown(
        f'<div class="hero center">'
        f'<h2>{scene["greeting"]}</h2>'
        f'</div>',
        unsafe_allow_html=True
    )

    # 전체 본문과 번역
    full_text = " ".join(
        pair[0] for pair in scene["sentences"]
    )

    full_translation = " ".join(
        pair[1] for pair in scene["sentences"]
    )

    # 전체 읽기
    st.markdown("### 📖 Full Reading")

    audio(
        full_text,
        "🔊 전체 듣기"
    )

    st.markdown(
        f'<div class="reading-text">{full_text}</div>',
        unsafe_allow_html=True
    )

    with st.expander("🇰🇷 전체 번역 보기"):
        st.write(full_translation)

    # 문장별 읽기
    st.markdown("### 🎧 Sentence by Sentence")

    for i, (english, korean) in enumerate(
        scene["sentences"], 1
    ):

        with st.container(border=True):

            st.caption(f"Sentence {i}")

            st.write(english)

            audio(english)

            with st.expander("번역 보기"):
                st.write(korean)

    # 학습 완료
    done = idx in progress["scenes"]

    if st.button(
        "✓ 학습 완료" if not done else "✓ 학습 완료됨",
        disabled=done,
        type="primary"
    ):

        progress["scenes"].append(idx)

        progress["scenes"] = sorted(
            set(progress["scenes"])
        )

        # 기존 학습 진도 저장
        save_progress()

        # 교사 대시보드에 학습 완료 기록 저장
        log_activity(
            activity_name=f'Reading - Scene {idx + 1}: {scene["title"]}',
            event_type="completion",
            details={
                "scene_number": idx + 1,
                "scene_title": scene["title"],
                "country": scene["country"]
            }
        )

        st.success(
            "이 장면의 학습을 완료했어요!"
        )

        st.rerun()


# --------------------------------
# Reading Quiz Tab
# --------------------------------

with tab_quiz:

    st.markdown(
        '<div class="card center">'
        '<div class="big-icon">🌏</div>'
        '<h3>Reading Comprehension</h3>'
        '<p>본문의 내용을 얼마나 잘 이해했는지 확인해 보세요.</p>'
        '<p>총 10문제 · 객관식 및 True / False</p>'
        '</div>',
        unsafe_allow_html=True
    )

    if st.button(
        "Start Reading Quiz",
        type="primary"
    ):

        start_quiz("reading")
        st.rerun()

