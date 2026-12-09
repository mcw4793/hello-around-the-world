
import streamlit as st

from app_pages.common import init_state, inject_css
from db_supabase import login_student, login_teacher, logout


# --------------------------------------------------
# Page configuration
# --------------------------------------------------

st.set_page_config(
    page_title="Hello Around the World",
    page_icon="🌍",
    layout="wide",
    initial_sidebar_state="collapsed",
)

init_state()
inject_css()


# --------------------------------------------------
# Login screen
# --------------------------------------------------

def render_login_screen():

    st.title("🌍 Hello Around the World")
    st.caption("로그인 유형을 선택해 주세요.")

    student_tab, teacher_tab = st.tabs(
        ["🎒 학생 로그인", "👩‍🏫 교사 로그인"]
    )

    # Student login
    with student_tab:

        st.subheader("학생 로그인")

        with st.form("student_login_form"):

            student_code = st.text_input(
                "학생 코드",
                placeholder="교사가 발급한 학생 코드"
            )

            password = st.text_input(
                "비밀번호",
                type="password"
            )

            submitted = st.form_submit_button(
                "학생 로그인",
                type="primary",
                use_container_width=True
            )

        if submitted:

            ok, student_info, message = login_student(
                student_code,
                password
            )

            if ok:
                st.success(message)
                st.rerun()

            else:
                st.error(message)

    # Teacher login
    with teacher_tab:

        st.subheader("교사 로그인")

        with st.form("teacher_login_form"):

            email = st.text_input(
                "교사 이메일",
                placeholder="교사용 Supabase 계정 이메일"
            )

            teacher_password = st.text_input(
                "비밀번호",
                type="password"
            )

            submitted = st.form_submit_button(
                "교사 로그인",
                type="primary",
                use_container_width=True
            )

        if submitted:

            ok, message = login_teacher(
                email,
                teacher_password
            )

            if ok:
                st.success(message)
                st.rerun()

            else:
                st.error(message)


# --------------------------------------------------
# Login check
# --------------------------------------------------

if not st.session_state.get("user"):

    render_login_screen()
    st.stop()


# --------------------------------------------------
# Role check
# --------------------------------------------------

role = st.session_state.get("role")

if role not in ["student", "teacher"]:

    logout()

    st.error("로그인 정보를 확인할 수 없습니다. 다시 로그인해 주세요.")
    st.stop()


# --------------------------------------------------
# Sidebar
# --------------------------------------------------

with st.sidebar:

    profile = st.session_state.get("profile", {})

    if role == "teacher":

        st.success("👩‍🏫 교사 모드")

        st.write(
            profile.get("display_name", "Teacher")
        )

    else:

        student = st.session_state.get("student", {})

        st.write(
            f"**{student.get('name', '')}** "
            f"({student.get('student_id', '')})"
        )

    st.divider()

    if st.button(
        "로그아웃",
        use_container_width=True
    ):

        logout()
        st.rerun()


# --------------------------------------------------
# Role-based navigation
# --------------------------------------------------

if role == "teacher":

    teacher_page = st.Page(
        "app_pages/teacher.py",
        title="Teacher Dashboard",
        icon="📊",
        default=True
    )

    pages = st.navigation(
        [teacher_page],
        position="top"
    )

else:

    home = st.Page(
        "app_pages/home.py",
        title="Home",
        icon="🏠",
        default=True
    )

    instruction = st.Page(
        "app_pages/instruction.py",
        title="Instruction",
        icon="📖"
    )

    vocabulary = st.Page(
        "app_pages/vocabulary.py",
        title="Vocabulary",
        icon="🗂️"
    )

    reading = st.Page(
        "app_pages/reading.py",
        title="Reading",
        icon="🌍"
    )

    grammar = st.Page(
        "app_pages/grammar.py",
        title="Grammar",
        icon="✏️"
    )

    guestbook = st.Page(
        "app_pages/guestbook.py",
        title="Guestbook",
        icon="💌"
    )

    pages = st.navigation(
        [
            home,
            instruction,
            vocabulary,
            reading,
            grammar,
            guestbook
        ],
        position="top"
    )


# --------------------------------------------------
# Run selected page
# --------------------------------------------------

pages.run()
