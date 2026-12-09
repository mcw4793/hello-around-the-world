
import csv
import io

import streamlit as st

from db_supabase import (
    create_student,
    fetch_all_students,
    fetch_student_logs,
    update_student_password,
    get_admin_client,
)


# --------------------------------------------------
# Access control
# --------------------------------------------------

if not st.session_state.get("user"):
    st.error("로그인이 필요합니다.")
    st.stop()

if st.session_state.get("role") != "teacher":
    st.error("교사 계정만 접근할 수 있습니다.")
    st.stop()


# --------------------------------------------------
# Helper functions
# --------------------------------------------------

def safe_percent(value):
    try:
        return max(0, min(100, int(value)))
    except (TypeError, ValueError):
        return 0


def get_progress_data():
    """학생별 user_progress 데이터를 가져옵니다."""
    try:
        admin = get_admin_client()

        result = (
            admin.table("user_progress")
            .select("*")
            .execute()
        )

        return {
            item["user_id"]: item.get("progress", {})
            for item in (result.data or [])
        }

    except Exception as e:
        st.error(f"학습 진도를 불러오지 못했습니다: {e}")
        return {}


def get_progress_summary(progress):
    """기존 progress 구조를 기준으로 진도율을 계산합니다."""

    meaning = safe_percent(progress.get("meaning", 0))
    spelling = safe_percent(progress.get("spelling", 0))
    reading = safe_percent(progress.get("reading", 0))
    third = safe_percent(progress.get("third", 0))
    imperative = safe_percent(progress.get("imperative", 0))

    scenes = progress.get("scenes", [])
    scene_count = len(scenes) if isinstance(scenes, list) else 0
    scene_percent = round(min(scene_count, 6) / 6 * 100)

    vocabulary = round((meaning + spelling) / 2)
    reading_total = round((reading + scene_percent) / 2)
    grammar = round((third + imperative) / 2)

    total = round(
        (vocabulary + reading_total + grammar) / 3
    )

    return {
        "전체 진도율": total,
        "Vocabulary": vocabulary,
        "Reading": reading_total,
        "Grammar": grammar,
        "완료 장면": f"{min(scene_count, 6)}/6",
    }


def make_csv(rows):
    if not rows:
        return None

    buffer = io.StringIO()

    writer = csv.DictWriter(
        buffer,
        fieldnames=list(rows[0].keys())
    )

    writer.writeheader()
    writer.writerows(rows)

    return buffer.getvalue().encode("utf-8-sig")


# --------------------------------------------------
# Header
# --------------------------------------------------

profile = st.session_state.get("profile", {})

st.title("📊 Teacher Dashboard")

st.caption(
    f"Welcome, {profile.get('display_name', 'Teacher')}! "
    "학생 계정과 학습 활동을 관리할 수 있습니다."
)


# --------------------------------------------------
# Load data
# --------------------------------------------------

students = fetch_all_students()
logs = fetch_student_logs()
progress_data = get_progress_data()

student_count = len(students)

quiz_logs = [
    log for log in logs
    if log.get("event_type") == "quiz"
]

activity_logs = [
    log for log in logs
    if log.get("event_type") in ["activity", "completion"]
]

col1, col2, col3 = st.columns(3)

with col1:
    st.metric("등록 학생 수", student_count)

with col2:
    st.metric("퀴즈 기록 수", len(quiz_logs))

with col3:
    st.metric("학습 활동 기록 수", len(activity_logs))


st.divider()


# --------------------------------------------------
# Tabs
# --------------------------------------------------

progress_tab, create_tab, students_tab, records_tab, quiz_tab = st.tabs(
    [
        "📈 학생별 학습 진도",
        "➕ 학생 계정 생성",
        "👥 학생 관리",
        "📚 학습 활동 기록",
        "📝 퀴즈 결과",
    ]
)


# --------------------------------------------------
# 1. Student progress
# --------------------------------------------------

with progress_tab:

    st.subheader("학생별 학습 진도")

    if students:

        progress_rows = []

        for student in students:

            user_id = student.get("user_id", "")
            progress = progress_data.get(user_id, {})

            summary = get_progress_summary(progress)

            progress_rows.append({
                "학생 코드": student.get("student_code", ""),
                "학생 이름": student.get("display_name", ""),
                **summary
            })

        st.dataframe(
            progress_rows,
            use_container_width=True,
            hide_index=True
        )

        selected_progress_student = st.selectbox(
            "자세히 볼 학생 선택",
            options=[
                f'{s.get("display_name", "")} ({s.get("student_code", "")})'
                for s in students
            ],
            key="progress_student_select"
        )

        selected_code = (
            selected_progress_student
            .rsplit("(", 1)[-1]
            .rstrip(")")
        )

        selected_student = next(
            (
                s for s in students
                if s.get("student_code") == selected_code
            ),
            None
        )

        if selected_student:

            student_progress = progress_data.get(
                selected_student.get("user_id", ""),
                {}
            )

            summary = get_progress_summary(student_progress)

            st.markdown(
                f'### {selected_student.get("display_name", "")} '
                f'({selected_code})'
            )

            for label in [
                "Vocabulary",
                "Reading",
                "Grammar",
                "전체 진도율"
            ]:

                value = summary[label]

                st.write(f"**{label} · {value}%**")
                st.progress(value / 100)

            st.caption(
                f'완료한 Reading 장면: {summary["완료 장면"]}'
            )

    else:
        st.info("등록된 학생이 없습니다.")


# --------------------------------------------------
# 2. Create student account
# --------------------------------------------------

with create_tab:

    st.subheader("새 학생 계정 만들기")

    st.info(
        "학생에게 발급할 학생 코드와 초기 비밀번호를 설정해 주세요. "
        "학생은 발급받은 정보로 로그인할 수 있습니다."
    )

    with st.form("create_student_form"):

        student_code = st.text_input(
            "학생 코드",
            placeholder="예: 20260101"
        )

        student_name = st.text_input(
            "학생 이름 또는 별칭",
            placeholder="예: Student 01"
        )

        student_password = st.text_input(
            "초기 비밀번호",
            type="password"
        )

        confirm_password = st.text_input(
            "비밀번호 확인",
            type="password"
        )

        submitted = st.form_submit_button(
            "학생 계정 생성",
            type="primary",
            use_container_width=True
        )

    if submitted:

        if not student_code.strip():
            st.error("학생 코드를 입력해 주세요.")

        elif not student_name.strip():
            st.error("학생 이름을 입력해 주세요.")

        elif student_password != confirm_password:
            st.error("두 비밀번호가 일치하지 않습니다.")

        else:

            ok, message = create_student(
                student_code,
                student_name,
                student_password
            )

            if ok:
                st.success(message)
                st.rerun()
            else:
                st.error(message)


# --------------------------------------------------
# 3. Student management
# --------------------------------------------------

with students_tab:

    st.subheader("등록된 학생 관리")

    if students:

        st.dataframe(
            [
                {
                    "학생 코드": item.get("student_code", ""),
                    "이름": item.get("display_name", ""),
                    "계정 생성일": item.get("created_at", "")
                }
                for item in students
            ],
            use_container_width=True,
            hide_index=True
        )

        st.divider()

        st.subheader("학생 비밀번호 변경")

        student_options = {
            (
                f"{item.get('display_name', '')} "
                f"({item.get('student_code', '')})"
            ): item.get("student_code")
            for item in students
        }

        with st.form("reset_student_password_form"):

            selected_student = st.selectbox(
                "학생 선택",
                options=list(student_options.keys())
            )

            new_password = st.text_input(
                "새 비밀번호",
                type="password"
            )

            confirm_new_password = st.text_input(
                "새 비밀번호 확인",
                type="password"
            )

            reset_submitted = st.form_submit_button(
                "비밀번호 변경",
                type="primary"
            )

        if reset_submitted:

            if new_password != confirm_new_password:
                st.error("두 비밀번호가 일치하지 않습니다.")

            elif len(new_password) < 8:
                st.error("비밀번호는 8자 이상이어야 합니다.")

            else:

                selected_code = student_options[selected_student]

                ok, message = update_student_password(
                    selected_code,
                    new_password
                )

                if ok:
                    st.success(message)
                else:
                    st.error(message)

    else:
        st.info("아직 등록된 학생이 없습니다.")


# --------------------------------------------------
# 4. Learning activity records
# --------------------------------------------------

with records_tab:

    st.subheader("학생 학습 활동 기록")

    if students:

        filter_options = ["전체 학생"] + [
            f"{item.get('display_name', '')} "
            f"({item.get('student_code', '')})"
            for item in students
        ]

        selected_filter = st.selectbox(
            "학생별 조회",
            filter_options,
            key="activity_student_filter"
        )

        if selected_filter == "전체 학생":
            filtered_logs = logs

        else:

            selected_code = (
                selected_filter
                .rsplit("(", 1)[-1]
                .rstrip(")")
            )

            filtered_logs = [
                log for log in logs
                if log.get("student_id") == selected_code
            ]

        if filtered_logs:

            activity_rows = [
                {
                    "학생 코드": log.get("student_id", ""),
                    "학생 이름": log.get("name", ""),
                    "학습 활동": log.get("activity_name", ""),
                    "활동 유형": log.get("event_type", ""),
                    "기록 시간": log.get("created_at", ""),
                    "세부 내용": str(log.get("details", ""))
                }
                for log in filtered_logs
            ]

            st.dataframe(
                activity_rows,
                use_container_width=True,
                hide_index=True
            )

            activity_csv = make_csv(activity_rows)

            st.download_button(
                "📥 학습 활동 CSV 다운로드",
                data=activity_csv,
                file_name="student_activity_records.csv",
                mime="text/csv",
                use_container_width=True
            )

        else:
            st.info("조회할 학습 활동 기록이 없습니다.")

    else:
        st.info("등록된 학생이 없습니다.")


# --------------------------------------------------
# 5. Quiz results
# --------------------------------------------------

with quiz_tab:

    st.subheader("학생 퀴즈 결과")

    if quiz_logs:

        quiz_rows = [
            {
                "학생 코드": log.get("student_id", ""),
                "학생 이름": log.get("name", ""),
                "퀴즈": log.get("activity_name", ""),
                "점수": log.get("score", ""),
                "만점": log.get("max_score", ""),
                "응시 시간": log.get("created_at", "")
            }
            for log in quiz_logs
        ]

        st.dataframe(
            quiz_rows,
            use_container_width=True,
            hide_index=True
        )

        quiz_csv = make_csv(quiz_rows)

        st.download_button(
            label="📥 퀴즈 결과 CSV 다운로드",
            data=quiz_csv,
            file_name="student_quiz_results.csv",
            mime="text/csv",
            use_container_width=True
        )

    else:

        st.info(
            "아직 저장된 퀴즈 결과가 없습니다. "
            "학생들이 퀴즈를 완료하면 이곳에 표시됩니다."
        )


# --------------------------------------------------
# Refresh
# --------------------------------------------------

st.divider()

if st.button("🔄 대시보드 새로고침"):
    st.rerun()

