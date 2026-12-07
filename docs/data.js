const field = (name, label, kind = "int", rules = {}) => ({name, label, kind, ...rules});
const text = (name, label, max, rules = {}) => field(name, label, "text", {max, ...rules});
const ref = (name, label, table) => field(name, label, "ref", {table});
const dept = ref("department_id", "Department", "departments");
const first = text("first_name", "First name", 60);
const last = text("last_name", "Last name", 60);
const email = field("email", "Email", "email", {max: 254, unique: true});

export const tables = {
  students: {title: "Students", singular: "student", fields: [
    field("student_id", "Student ID"), first, last, email,
    field("enrollment_year", "Enrollment year", "int", {min: 1900, max: 9999}), dept,
  ]},
  departments: {title: "Departments", singular: "department", fields: [
    field("department_id", "Department ID"),
    text("department_name", "Department name", 100, {unique: true}),
    text("office_location", "Office location", 100, {optional: true}),
  ]},
  instructors: {title: "Instructors", singular: "instructor", fields: [
    field("instructor_id", "Instructor ID"), first, last, email, dept,
  ]},
  courses: {title: "Courses", singular: "course", fields: [
    field("course_id", "Course ID"), text("course_code", "Course code", 20, {unique: true}),
    text("course_name", "Course name", 150), field("credits", "Credits", "int", {min: 1}), dept,
  ]},
  sections: {title: "Sections", singular: "section", fields: [
    field("section_id", "Section ID"), field("section_number", "Section number", "int", {min: 1}),
    ref("course_id", "Course", "courses"), ref("instructor_id", "Instructor", "instructors"),
    ref("semester_id", "Semester", "semesters"), ref("classroom_id", "Classroom", "classrooms"),
    field("meeting_day", "Meeting day", "choice", {choices: ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]}),
    field("start_time", "Start time", "time"), field("end_time", "End time", "time"),
    field("max_capacity", "Max capacity", "int", {min: 1}),
  ], uniqueTogether: ["course_id", "semester_id", "section_number"]},
  enrollments: {title: "Enrollments", singular: "enrollment", fields: [
    field("enrollment_id", "Enrollment ID"), ref("student_id", "Student", "students"),
    ref("section_id", "Section", "sections"), field("enrollment_date", "Enrollment date", "date"),
    field("status", "Status", "choice", {choices: ["Active", "Dropped", "Completed"]}),
    field("final_grade", "Final grade", "grade", {optional: true}),
  ], uniqueTogether: ["student_id", "section_id"]},
};

const sample = {
  departments: [
    {department_id: 1, department_name: "Computer Science", office_location: "A-104"},
    {department_id: 2, department_name: "Mathematics", office_location: "B-201"},
    {department_id: 3, department_name: "Engineering", office_location: "C-102"},
  ],
  students: [
    {student_id: 1001, first_name: "Maya", last_name: "Rivera", email: "maya.rivera@example.edu", enrollment_year: 2024, department_id: 1},
    {student_id: 1002, first_name: "Omar", last_name: "Nasser", email: "omar.nasser@example.edu", enrollment_year: 2025, department_id: 1},
    {student_id: 1003, first_name: "Lina", last_name: "Haddad", email: "lina.haddad@example.edu", enrollment_year: 2024, department_id: 2},
    {student_id: 1004, first_name: "Deniz", last_name: "Acar", email: "deniz.acar@example.edu", enrollment_year: 2026, department_id: 3},
  ],
  instructors: [
    {instructor_id: 201, first_name: "Selin", last_name: "Aras", email: "selin.aras@example.edu", department_id: 1},
    {instructor_id: 202, first_name: "Samir", last_name: "Khalil", email: "samir.khalil@example.edu", department_id: 2},
    {instructor_id: 203, first_name: "Nora", last_name: "Chen", email: "nora.chen@example.edu", department_id: 3},
  ],
  courses: [
    {course_id: 301, course_code: "CS201", course_name: "Database Systems", credits: 4, department_id: 1},
    {course_id: 302, course_code: "MAT101", course_name: "Calculus I", credits: 3, department_id: 2},
    {course_id: 303, course_code: "ENG110", course_name: "Engineering Design", credits: 3, department_id: 3},
  ],
  semesters: [
    {semester_id: 1, label: "Fall 2026"},
    {semester_id: 2, label: "Spring 2027"},
  ],
  classrooms: [
    {classroom_id: 401, label: "Engineering 101"},
    {classroom_id: 402, label: "Science 203"},
  ],
  sections: [
    {section_id: 501, section_number: 1, course_id: 301, instructor_id: 201, semester_id: 1, classroom_id: 401, meeting_day: "Mon", start_time: "09:00", end_time: "10:30", max_capacity: 35},
    {section_id: 502, section_number: 1, course_id: 302, instructor_id: 202, semester_id: 1, classroom_id: 402, meeting_day: "Tue", start_time: "11:00", end_time: "12:30", max_capacity: 30},
  ],
  enrollments: [
    {enrollment_id: 601, student_id: 1001, section_id: 501, enrollment_date: "2026-09-14", status: "Active", final_grade: null},
    {enrollment_id: 602, student_id: 1003, section_id: 502, enrollment_date: "2026-09-14", status: "Completed", final_grade: 91.5},
  ],
};

export function demoRecords() {
  return structuredClone(sample);
}

export function referenceLabel(table, row) {
  switch (table) {
    case "departments": return row.department_name;
    case "students":
    case "instructors": return row.first_name + " " + row.last_name;
    case "courses": return row.course_code + " · " + row.course_name;
    case "sections": return "Course " + row.course_id + " · Section " + row.section_number;
    default: return row.label;
  }
}

export function searchRecords(records, tableName, query) {
  const {fields} = tables[tableName];
  const term = query.trim().toLowerCase();
  return records[tableName]
    .filter(row => fields.some(({name, kind, table}) => {
      const value = row[name];
      if (String(value ?? "").toLowerCase().includes(term)) return true;
      if (kind !== "ref") return false;
      const related = records[table].find(item => item[name] === value);
      return related && referenceLabel(table, related).toLowerCase().includes(term);
    }))
    .sort((a, b) => a[fields[0].name] - b[fields[0].name]);
}

function parse(field, value, records) {
  const {label, kind, min, max} = field;
  if (!value) {
    if (field.optional) return null;
    throw new Error(label + " is required.");
  }
  if (kind === "int" || kind === "ref") {
    const number = Number(value);
    if (!/^-?\d+$/.test(value) || !Number.isInteger(number) ||
        number < (min ?? -2147483648) || number > (max ?? 2147483647)) {
      throw new Error(label + " must be a whole number in the allowed range.");
    }
    if (kind === "ref" && !records[field.table].some(item => item[field.name] === number)) {
      throw new Error("Choose an existing " + label.toLowerCase() + ".");
    }
    return number;
  }
  if (kind === "grade") {
    if (!/^\d{1,3}(\.\d{1,2})?$/.test(value) || Number(value) > 100) {
      throw new Error("Final grade must be between 0 and 100, with up to two decimal places.");
    }
    return Number(value);
  }
  if (kind === "choice" && !field.choices.includes(value)) throw new Error("Choose a valid " + label.toLowerCase() + ".");
  if (kind === "time" && !/^([01]\d|2[0-3]):[0-5]\d$/.test(value)) throw new Error(label + " must be a valid time.");
  if (kind === "date") {
    const date = new Date(value + "T00:00:00Z");
    if (!/^\d{4}-\d{2}-\d{2}$/.test(value) || value < "1000-01-01" ||
        Number.isNaN(+date) || date.toISOString().slice(0, 10) !== value) {
      throw new Error(label + " must be a valid date.");
    }
  }
  if (max && [...value].length > max) throw new Error(label + " is too long.");
  if (kind === "email" && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(value)) {
    throw new Error("Enter a valid email address.");
  }
  return value;
}

export function saveRecord(records, tableName, values, selectedId = null) {
  const {fields, uniqueTogether} = tables[tableName];
  const key = fields[0].name;
  const row = {};
  for (const field of fields) {
    try {
      row[field.name] = field.name === key && selectedId !== null
        ? selectedId : parse(field, String(values[field.name] ?? "").trim(), records);
    } catch (error) {
      error.field = field.name;
      throw error;
    }
  }
  const current = records[tableName];
  if (current.some(item => item[key] !== selectedId && item[key] === row[key])) {
    throw new Error("A record already uses that ID.");
  }
  for (const {name, label, unique} of fields) {
    if (unique && current.some(item => item[key] !== selectedId && item[name].toLowerCase() === row[name].toLowerCase())) {
      throw new Error(label + " is already in use.");
    }
  }
  if (uniqueTogether && current.some(item => item[key] !== selectedId && uniqueTogether.every(name => item[name] === row[name]))) {
    throw new Error(tableName === "enrollments"
      ? "This student is already enrolled in that section."
      : "This course already has that section number in the selected semester.");
  }
  if (tableName === "sections" && row.end_time <= row.start_time) {
    throw new Error("End time must be later than start time.");
  }
  if (tableName === "enrollments" && (row.status === "Completed") !== (row.final_grade !== null)) {
    throw new Error("Enter a final grade only for completed enrollments.");
  }
  if (selectedId !== null && !current.some(item => item[key] === selectedId)) {
    throw new Error("This record no longer exists. Close the form and try again.");
  }
  return {
    ...records,
    [tableName]: selectedId === null ? [...current, row] : current.map(item => item[key] === selectedId ? row : item),
  };
}
