import bcrypt

from src.database.config import supabase


def hash_pass(pwd):
    return bcrypt.hashpw(
        pwd.encode(),
        bcrypt.gensalt()
    ).decode()


def check_pass(pwd, hashed):
    return bcrypt.checkpw(
        pwd.encode(),
        hashed.encode()
    )


# ---------------- TEACHER FUNCTIONS ----------------

def check_teacher_exists(username):

    # Check if username already exists
    response = supabase.table("teachers").select("username").eq(
        "username", username
    ).execute()

    return len(response.data) > 0


def create_teacher(username, password, name):

    data = {
        "username": username,
        "password": hash_pass(password),
        "name": name
    }

    response = supabase.table("teachers").insert(data).execute()

    return response.data


def teacher_login(username, password):

    response = supabase.table("teachers").select("*").eq(
        "username", username
    ).execute()

    if response.data:

        teacher = response.data[0]

        if check_pass(password, teacher["password"]):
            return teacher

    return None


# ---------------- STUDENT FUNCTIONS ----------------

def get_all_students():
    response = supabase.table("students").select("*").execute()
    return response.data


def create_student(new_name, face_embedding=None, voice_embedding=None):

    data = {
        "name": new_name,
        "face_embedding": face_embedding,
        "voice_embedding": voice_embedding
    }

    response = supabase.table("students").insert(data).execute()

    return response.data


# ---------------- SUBJECT FUNCTIONS ----------------

def create_subject(subject_code, name, section, teacher_id):

    data = {
        "subject_code": subject_code,
        "name": name,
        "section": section,
        "teacher_id": teacher_id
    }

    response = supabase.table("subjects").insert(data).execute()

    return response.data


def get_teacher_subjects(teacher_id):

    response = supabase.table("subjects").select(
        "*, subject_students(count), attendance_logs(timestamp)"
    ).eq("teacher_id", teacher_id).execute()

    subjects = response.data

    for sub in subjects:

        # Total students (comes back as [{"count": N}])
        students = sub.get("subject_students") or []
        sub["total_students"] = students[0].get("count", 0) if students else 0

        # Total classes = number of unique attendance timestamps
        attendance = sub.get("attendance_logs") or []
        sub["total_classes"] = len({log["timestamp"] for log in attendance})

        # Remove the raw nested data
        sub.pop("subject_students", None)
        sub.pop("attendance_logs", None)

    return subjects


def get_subject_by_code(subject_code):

    response = supabase.table("subjects").select("*").eq(
        "subject_code", subject_code
    ).execute()

    return response.data[0] if response.data else None


# ---------------- ENROLLMENT FUNCTIONS ----------------

def is_student_enrolled(student_id, subject_id):

    response = supabase.table("subject_students").select("student_id").eq(
        "student_id", student_id
    ).eq("subject_id", subject_id).execute()

    return len(response.data) > 0


def enroll_student_to_subject(student_id, subject_id):

    data = {"student_id": student_id, "subject_id": subject_id}

    response = supabase.table("subject_students").insert(data).execute()

    return response.data


def unenroll_student_to_subject(student_id, subject_id):

    response = supabase.table("subject_students").delete().eq(
        "student_id", student_id
    ).eq("subject_id", subject_id).execute()

    return response.data


# ---------------- STUDENT DASHBOARD FUNCTIONS ----------------

def get_student_subjects(student_id):

    response = supabase.table("subject_students").select(
        "subject_id, subjects(subject_id, name, subject_code, section, teacher_id)"
    ).eq("student_id", student_id).execute()

    # Flatten: return a plain list of subject dicts
    return [row["subjects"] for row in response.data if row.get("subjects")]


def get_student_attendance(student_id):

    response = supabase.table("attendance_logs").select("*").eq(
        "student_id", student_id
    ).execute()

    return response.data


# ---------------- ATTENDANCE FUNCTIONS ----------------

def create_attendance(logs):

    response = supabase.table("attendance_logs").insert(logs).execute()

    return response.data


def get_attendance_for_teacher(teacher_id):

    response = (
        supabase.table("attendance_logs")
        .select("*, subjects!inner(*)")
        .eq("subjects.teacher_id", teacher_id)
        .execute()
    )

    return response.data