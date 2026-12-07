"""The tables and constraints documented in CampusDB Final Report, section 4.1."""

import hashlib
import re
import secrets
from dataclasses import dataclass
from datetime import date, time, timedelta
from decimal import Decimal


@dataclass(frozen=True)
class Field:
    name: str
    label: str
    kind: str = "integer"
    length: int = 0
    optional: bool = False
    choices: tuple[str, ...] = ()
    width: int = 125


@dataclass(frozen=True)
class Table:
    name: str
    title: str
    fields: tuple[Field, ...]

    @property
    def key(self):
        return self.fields[0].name

    @property
    def visible_fields(self):
        return tuple(field for field in self.fields if field.kind != "password")


DEPARTMENT_ID = Field("department_id", "Department ID")
STUDENT_ID = Field("student_id", "Student ID")
COURSE_ID = Field("course_id", "Course ID")
SECTION_ID = Field("section_id", "Section ID")
INSTRUCTOR_ID = Field("instructor_id", "Instructor ID")
SEMESTER_ID = Field("semester_id", "Semester ID")
CLASSROOM_ID = Field("classroom_id", "Classroom ID")
FIRST_NAME = Field("first_name", "First name", "text", 60, width=145)
LAST_NAME = Field("last_name", "Last name", "text", 60, width=145)
EMAIL = Field("email", "Email", "email", 254, width=235)

TABLES = (
    Table("Student", "Students", (
        STUDENT_ID, FIRST_NAME, LAST_NAME, EMAIL,
        Field("enrollment_year", "Enrollment year"), DEPARTMENT_ID,
    )),
    Table("Department", "Departments", (
        DEPARTMENT_ID,
        Field("department_name", "Department name", "text", 100, width=250),
        Field("office_location", "Office location", "text", 100, optional=True, width=170),
    )),
    Table("Instructor", "Instructors", (
        INSTRUCTOR_ID, FIRST_NAME, LAST_NAME, EMAIL, DEPARTMENT_ID,
    )),
    Table("Course", "Courses", (
        COURSE_ID,
        Field("course_code", "Course code", "text", 20),
        Field("course_name", "Course name", "text", 150, width=250),
        Field("credits", "Credits", width=85), DEPARTMENT_ID,
    )),
    Table("Semester", "Semesters", (
        SEMESTER_ID, Field("semester_name", "Semester name", "text", 20, width=155),
        Field("academic_year", "Academic year", "text", 9),
        Field("start_date", "Start date", "date"), Field("end_date", "End date", "date"),
    )),
    Table("Classroom", "Classrooms", (
        CLASSROOM_ID, Field("building_name", "Building name", "text", 100, width=200),
        Field("room_number", "Room number", "text", 20), Field("capacity", "Capacity"),
    )),
    Table("Section", "Sections", (
        SECTION_ID, Field("section_number", "Section number"), COURSE_ID, INSTRUCTOR_ID,
        SEMESTER_ID, CLASSROOM_ID,
        Field("meeting_day", "Meeting day", "choice", choices=("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")),
        Field("start_time", "Start time", "time", width=100),
        Field("end_time", "End time", "time", width=100),
        Field("max_capacity", "Max capacity"),
    )),
    Table("Enrollment", "Enrollments", (
        Field("enrollment_id", "Enrollment ID"), STUDENT_ID, SECTION_ID,
        Field("enrollment_date", "Enrollment date", "date"),
        Field("status", "Status", "choice", choices=("Active", "Dropped", "Completed")),
        Field("final_grade", "Final grade", "grade", optional=True, width=105),
    )),
    Table("UserAccount", "User Accounts", (
        Field("account_id", "Account ID"),
        Field("username", "Username", "text", 60, width=175),
        Field("role", "Role", "choice", choices=("Student", "Instructor", "Administrator"), width=150),
        Field("student_id", "Student ID", optional=True),
        Field("instructor_id", "Instructor ID", optional=True),
        Field("password_hash", "Password", "password"),
    )),
)

REFERENCES = {
    "department_id": ("Department", ("department_name",)),
    "student_id": ("Student", ("first_name", "last_name")),
    "section_id": ("Section", ("course_id", "section_number", "semester_id")),
    "instructor_id": ("Instructor", ("first_name", "last_name")),
    "course_id": ("Course", ("course_code", "course_name")),
    "semester_id": ("Semester", ("semester_name", "academic_year")),
    "classroom_id": ("Classroom", ("building_name", "room_number")),
}


def parse_value(field, text):
    if field.kind == "password":
        if not text.strip() or len(text) > 256:
            raise ValueError("Enter a password from 1 to 256 characters.")
        salt = secrets.token_bytes(16)
        iterations = 600_000
        digest = hashlib.pbkdf2_hmac("sha256", text.encode(), salt, iterations)
        return f"pbkdf2_sha256${iterations}${salt.hex()}${digest.hex()}"

    value = text.strip()
    if not value:
        if field.optional:
            return None
        raise ValueError(f"{field.label} is required.")

    match field.kind:
        case "integer":
            if not re.fullmatch(r"[+-]?[0-9]+", value) or len(value) > 11:
                raise ValueError(f"{field.label} must be a 32-bit whole number.")
            number = int(value)
            if not -(2**31) <= number < 2**31:
                raise ValueError(f"{field.label} must be a 32-bit whole number.")
            if field.name == "enrollment_year" and not 1900 <= number <= 9999:
                raise ValueError("Enrollment year must be between 1900 and 9999.")
            if field.name in {"credits", "section_number", "max_capacity", "capacity"} and number < 1:
                raise ValueError(f"{field.label} must be greater than zero.")
            return number

        case "date":
            if re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
                try:
                    parsed = date.fromisoformat(value)
                    if parsed.year >= 1000:
                        return parsed
                except ValueError:
                    pass
            raise ValueError(f"{field.label} must be a valid date in YYYY-MM-DD format.")

        case "time":
            if re.fullmatch(r"(?:[01][0-9]|2[0-3]):[0-5][0-9](?::[0-5][0-9])?", value):
                parsed = time.fromisoformat(value)
                return timedelta(hours=parsed.hour, minutes=parsed.minute, seconds=parsed.second)
            raise ValueError(f"{field.label} must be a 24-hour time in HH:MM or HH:MM:SS format.")

        case "grade":
            if re.fullmatch(r"[0-9]{1,3}(?:\.[0-9]{1,2})?", value):
                grade = Decimal(value)
                if grade <= 100:
                    return grade
            raise ValueError("Final grade must be between 0 and 100 with up to two decimal places.")

        case "choice":
            if value not in field.choices:
                raise ValueError(f"Choose a value for {field.label.lower()}.")

        case "email" | "text":
            if len(value) > field.length:
                raise ValueError(f"{field.label} must be {field.length} characters or fewer.")
            if field.kind == "email" and not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", value):
                raise ValueError("Enter an email address such as name@example.edu.")

    return value


def validate_record(table, record):
    if table.name == "Semester" and record["end_date"] <= record["start_date"]:
        raise ValueError("End date must be later than start date.")
    if table.name == "Section" and record["end_time"] <= record["start_time"]:
        raise ValueError("End time must be later than start time.")
    if table.name == "Enrollment":
        completed = record["status"] == "Completed"
        has_grade = record["final_grade"] is not None
        if completed and not has_grade:
            raise ValueError("Enter a final grade for a completed enrollment.")
        if has_grade and not completed:
            raise ValueError("Clear the final grade for an active or dropped enrollment.")
    if table.name == "UserAccount":
        has_student = record["student_id"] is not None
        has_instructor = record["instructor_id"] is not None
        if record["role"] == "Student" and (not has_student or has_instructor):
            raise ValueError("A student account must link to a student only.")
        if record["role"] == "Instructor" and (not has_instructor or has_student):
            raise ValueError("An instructor account must link to an instructor only.")
        if record["role"] == "Administrator" and (has_student or has_instructor):
            raise ValueError("Clear both linked IDs for an administrator account.")


def display_value(value):
    if value is None:
        return ""
    if isinstance(value, timedelta):
        seconds = int(value.total_seconds())
        hours, remainder = divmod(abs(seconds), 3600)
        minutes, seconds_part = divmod(remainder, 60)
        sign = "-" if seconds < 0 else ""
        return f"{sign}{hours:02}:{minutes:02}:{seconds_part:02}"
    return str(value)
