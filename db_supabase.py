
import re
import copy
import streamlit as st
from supabase import create_client


# --------------------------------------------------
# Supabase clients
# --------------------------------------------------

def get_client():
    """일반 사용자 인증 및 본인 데이터 접근용 클라이언트"""

    url = st.secrets["SUPABASE_URL"]

    key = st.secrets.get(
        "SUPABASE_KEY",
        st.secrets.get("SUPABASE_PUBLISHABLE_KEY", "")
    )

    if not key:
        raise ValueError("Supabase Publishable Key 설정을 확인해 주세요.")

    return create_client(url, key)


def get_admin_client():
    """교사용 계정 관리 및 전체 데이터 조회용 서버 클라이언트"""

    url = st.secrets["SUPABASE_URL"]

    secret = st.secrets.get(
        "SUPABASE_SECRET_KEY",
        st.secrets.get("SUPABASE_SERVICE_ROLE_KEY", "")
    )

    if not secret:
        raise ValueError("Supabase Secret Key 설정을 확인해 주세요.")

    return create_client(url, secret)


# --------------------------------------------------
# Internal student email
# --------------------------------------------------

def student_email(student_code):
    """학생 코드로 Supabase 내부 인증 이메일 생성"""

    code = str(student_code).strip()

    if not re.fullmatch(r"[A-Za-z0-9_-]{3,30}", code):
        raise ValueError(
            "학생 코드는 3~30자의 영문, 숫자, - 또는 _만 사용할 수 있습니다."
        )

    return f"{code.lower()}@students.example.invalid"


# --------------------------------------------------
# Session setup
# --------------------------------------------------

def set_login_session(client, user, profile):

    st.session_state["supabase"] = client
    st.session_state["user"] = user
    st.session_state["profile"] = profile
    st.session_state["role"] = profile["role"]

    if profile["role"] == "student":

        st.session_state["student"] = {
            "student_id": profile.get("student_code", ""),
            "name": profile.get("display_name", "")
        }


def load_student_progress():

    """로그인한 학생의 클라우드 학습 진도 불러오기"""

    try:
        from app_pages.common import (
            DEFAULT_PROGRESS,
            load_cloud_data
        )

        # 이전 계정의 진도가 남지 않도록 초기화
        st.session_state["progress"] = copy.deepcopy(
            DEFAULT_PROGRESS
        )

        load_cloud_data()

    except Exception as exc:
        st.warning(
            f"저장된 학습 진도를 불러오지 못했습니다: {exc}"
        )


# --------------------------------------------------
# Student login
# --------------------------------------------------

def login_student(student_code, password):

    try:
        code = str(student_code).strip()

        if not code or not password:
            return False, None, "학생 코드와 비밀번호를 입력해 주세요."

        client = get_client()

        response = client.auth.sign_in_with_password({
            "email": student_email(code),
            "password": password
        })

        user = response.user

        result = (
            client.table("profiles")
            .select("*")
            .eq("user_id", user.id)
            .maybe_single()
            .execute()
        )

        profile = result.data

        if not profile or profile.get("role") != "student":
            client.auth.sign_out()
            return False, None, "학생 계정을 확인할 수 없습니다."

        if profile.get("student_code", "").lower() != code.lower():
            client.auth.sign_out()
            return False, None, "학생 코드가 일치하지 않습니다."

        set_login_session(client, user, profile)

        # 학생의 기존 학습 진도 불러오기
        load_student_progress()

        return True, {
            "student_id": profile.get("student_code"),
            "name": profile.get("display_name")
        }, "로그인에 성공했습니다."

    except Exception:
        return (
            False,
            None,
            "로그인에 실패했습니다. 학생 코드와 비밀번호를 확인해 주세요."
        )


# --------------------------------------------------
# Teacher login
# --------------------------------------------------

def login_teacher(email, password):

    try:
        if not email.strip() or not password:
            return False, "이메일과 비밀번호를 입력해 주세요."

        client = get_client()

        response = client.auth.sign_in_with_password({
            "email": email.strip(),
            "password": password
        })

        user = response.user

        result = (
            client.table("profiles")
            .select("*")
            .eq("user_id", user.id)
            .maybe_single()
            .execute()
        )

        profile = result.data

        if not profile or profile.get("role") != "teacher":
            client.auth.sign_out()
            return False, "교사 권한이 없는 계정입니다."

        set_login_session(client, user, profile)

        return True, "교사 로그인에 성공했습니다."

    except Exception:
        return False, "교사 로그인에 실패했습니다. 이메일과 비밀번호를 확인해 주세요."


# --------------------------------------------------
# Student account management
# --------------------------------------------------

def create_student(student_code, display_name, password):

    admin = None
    created_user_id = None

    try:
        code = str(student_code).strip()
        name = str(display_name).strip()

        if not code or not name or not password:
            return False, "학생 코드, 이름, 비밀번호를 모두 입력해 주세요."

        if len(password) < 8:
            return False, "비밀번호는 8자 이상으로 설정해 주세요."

        email = student_email(code)

        admin = get_admin_client()

        existing = (
            admin.table("profiles")
            .select("user_id")
            .eq("student_code", code)
            .execute()
        )

        if existing.data:
            return False, "이미 등록된 학생 코드입니다."

        response = admin.auth.admin.create_user({
            "email": email,
            "password": password,
            "email_confirm": True
        })

        user = response.user
        created_user_id = user.id

        admin.table("profiles").insert({
            "user_id": user.id,
            "role": "student",
            "student_code": code,
            "display_name": name
        }).execute()

        return True, f"{name} 학생 계정이 생성되었습니다."

    except Exception as exc:

        # 프로필 생성 실패 시 인증 사용자도 정리
        if admin and created_user_id:
            try:
                admin.auth.admin.delete_user(created_user_id)
            except Exception:
                pass

        return False, f"학생 계정 생성에 실패했습니다: {exc}"


def update_student_password(student_code, new_password):

    try:
        if len(new_password) < 8:
            return False, "비밀번호는 8자 이상이어야 합니다."

        admin = get_admin_client()

        result = (
            admin.table("profiles")
            .select("user_id")
            .eq("student_code", str(student_code).strip())
            .eq("role", "student")
            .single()
            .execute()
        )

        user_id = result.data["user_id"]

        admin.auth.admin.update_user_by_id(
            user_id,
            {"password": new_password}
        )

        return True, "학생 비밀번호가 변경되었습니다."

    except Exception as exc:
        return False, f"비밀번호 변경에 실패했습니다: {exc}"


# --------------------------------------------------
# Teacher dashboard data
# --------------------------------------------------

def fetch_all_students():

    try:
        admin = get_admin_client()

        result = (
            admin.table("profiles")
            .select("user_id, student_code, display_name, created_at")
            .eq("role", "student")
            .order("created_at")
            .execute()
        )

        return result.data or []

    except Exception as exc:
        st.error(f"학생 목록을 불러오지 못했습니다: {exc}")
        return []


def fetch_student_logs(student_code=None):

    try:
        admin = get_admin_client()

        query = (
            admin.table("learning_records")
            .select("*")
            .order("created_at", desc=True)
        )

        if student_code:

            profile_result = (
                admin.table("profiles")
                .select("user_id")
                .eq("student_code", str(student_code))
                .eq("role", "student")
                .single()
                .execute()
            )

            query = query.eq(
                "user_id",
                profile_result.data["user_id"]
            )

        result = query.execute()
        logs = result.data or []

        profiles = fetch_all_students()

        names = {
            item["user_id"]: {
                "student_id": item.get("student_code", ""),
                "name": item.get("display_name", "")
            }
            for item in profiles
        }

        for log in logs:

            student = names.get(log.get("user_id"), {})

            log["student_id"] = student.get("student_id", "")
            log["name"] = student.get("name", "")

        return logs

    except Exception as exc:
        st.error(f"학습 기록을 불러오지 못했습니다: {exc}")
        return []


# --------------------------------------------------
# Logout
# --------------------------------------------------

def logout():

    client = st.session_state.get("supabase")

    if client:
        try:
            client.auth.sign_out()
        except Exception:
            pass

    for key in [
        "supabase",
        "user",
        "profile",
        "role",
        "student",
        "teacher_authenticated",
        "quiz",
        "cloud_loaded"
    ]:
        st.session_state.pop(key, None)

