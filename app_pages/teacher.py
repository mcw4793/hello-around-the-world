
import csv
import io
import streamlit as st

from db_supabase import (
    create_student,
    fetch_all_students,
    fetch_student_logs,
    update_student_password,
)


st.set_page_config(
    page_title="교사용 대시보드 | Hello Around the World",
    page_icon="📊",
    layout="wide",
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

create_tab, students_tab, records_tab, quiz_tab = st.tabs(
    [
        "➕ 학생 계정 생성",
        "👥 학생 관리",
        "📚 학습 활동 기록",
        "📝 퀴즈 결과",
    ]
)


# --------------------------------------------------
# 1. Create student account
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
# 2. Student management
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
# 3. Learning activity records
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
            selected_code = selected_filter.rsplit("(", 1)[-1].rstrip(")")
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
        else:
            st.info("조회할 학습 활동 기록이 없습니다.")

    else:
        st.info("등록된 학생이 없습니다.")


# --------------------------------------------------
# 4. Quiz results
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

        # CSV download
        csv_buffer = io.StringIO()

        writer = csv.DictWriter(
            csv_buffer,
            fieldnames=list(quiz_rows[0].keys())
        )

        writer.writeheader()
        writer.writerows(quiz_rows)

        st.download_button(
            label="📥 퀴즈 결과 CSV 다운로드",
            data=csv_buffer.getvalue().encode("utf-8-sig"),
            file_name="student_quiz_results.csv",
            mime="text/csv",
            use_container_width=True
        )

    else:
        st.info(
            "아직 저장된 퀴즈 결과가 없습니다. "
            "학생들이 퀴즈를 완료하면 이곳에 표시됩니다."
        )


st.divider()

if st.button("🔄 대시보드 새로고침"):
    st.rerun()
