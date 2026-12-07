import {demoRecords, referenceLabel, saveRecord, searchRecords, tables} from "./data.js";

const storageKey = "campusdb.web-demo.v1";
const byId = id => document.getElementById(id);
const search = byId("search");
const editor = byId("editor");
const form = byId("edit-form");
const formError = byId("form-error");
const notice = byId("notice");
const navigation = byId("navigation");
let records = demoRecords();
let tableName = "students";
let selectedId = null;
let storageAvailable = true;

function storedRecords(fallback) {
  try {
    const saved = localStorage.getItem(storageKey);
    if (saved) {
      const data = JSON.parse(saved);
      if (data && Object.keys(fallback).every(key => Array.isArray(data[key]))) return data;
    }
  } catch {
    storageAvailable = false;
  }
  return fallback;
}

function element(tag, text = "") {
  const node = document.createElement(tag);
  node.textContent = text;
  return node;
}

function button(text, action) {
  const control = element("button", text);
  control.type = "button";
  control.addEventListener("click", action);
  return control;
}

function renderRows() {
  const {fields} = tables[tableName];
  const results = searchRecords(records, tableName, search.value);
  const body = byId("record-rows");
  const bodyRows = results.map(row => {
    const line = element("tr");
    for (const field of fields) {
      const value = row[field.name];
      const display = field.kind === "grade" && value !== null
        ? value.toFixed(2) : String(value ?? "—");
      line.append(element("td", display));
    }
    const id = row[fields[0].name];
    const actions = element("td");
    const edit = button("Edit", () => openEditor(row));
    edit.setAttribute("aria-label", "Edit record " + id);
    actions.append(edit);
    line.append(actions);
    return line;
  });
  if (!bodyRows.length) {
    const line = element("tr");
    const cell = element("td", "No matching records.");
    cell.className = "empty";
    cell.colSpan = fields.length + 1;
    line.append(cell);
    bodyRows.push(line);
  }
  body.replaceChildren(...bodyRows);
  const count = results.length;
  byId("record-count").textContent = count + " of " + records[tableName].length + " records";
}

function showTable(name) {
  tableName = name;
  search.value = "";
  notice.textContent = "";
  for (const link of navigation.children) {
    link.setAttribute("aria-current", String(link.dataset.table === name));
  }
  const table = tables[name];
  byId("table-title").textContent = table.title;
  byId("subtitle").textContent = "View, search, and manage " + table.title.toLowerCase() + ".";
  const header = element("tr");
  for (const field of table.fields) {
    const cell = element("th", field.kind === "ref" ? field.label + " ID" : field.label);
    cell.scope = "col";
    header.append(cell);
  }
  header.append(element("th", "Actions"));
  byId("column-headings").replaceChildren(header);
  renderRows();
}

function inputFor(field, record, locked) {
  let input;
  const value = record?.[field.name] ?? "";
  if (field.kind === "choice" || field.kind === "ref") {
    input = element("select");
    const blank = element("option", "Choose " + field.label.toLowerCase());
    blank.value = "";
    input.append(blank);
    if (field.kind === "choice") {
      for (const choice of field.choices) input.append(element("option", choice));
    } else {
      for (const item of records[field.table]) {
        const option = element("option", item[field.name] + " · " + referenceLabel(field.table, item));
        option.value = item[field.name];
        input.append(option);
      }
    }
  } else {
    input = element("input");
    input.type = ["email", "date", "time"].includes(field.kind) ? field.kind : "text";
    if (field.kind === "int") input.inputMode = "numeric";
    if (field.kind === "grade") input.inputMode = "decimal";
    if (["email", "text"].includes(field.kind)) input.maxLength = field.max;
    input.readOnly = locked;
  }
  input.value = value;
  input.name = field.name;
  input.required = !field.optional && !locked;
  return input;
}

function openEditor(record = null) {
  records = storedRecords(records);
  const {singular, fields} = tables[tableName];
  selectedId = record?.[fields[0].name] ?? null;
  const current = record && records[tableName].find(row => row[fields[0].name] === selectedId);
  if (record && !current) {
    renderRows();
    notice.textContent = "This record is no longer available.";
    return;
  }
  byId("editor-title").textContent = record ? "Edit " + singular + " #" + selectedId : "Add " + singular;
  const inputs = fields.map((field, index) => {
    const locked = index === 0 && selectedId !== null;
    const label = element("label", field.label + (field.optional || locked ? "" : " *"));
    label.append(inputFor(field, current, locked));
    return label;
  });
  byId("fields").replaceChildren(...inputs);
  formError.textContent = "";
  editor.showModal();
  form.querySelector("input:not([readonly]), select")?.focus();
}

form.addEventListener("submit", event => {
  event.preventDefault();
  formError.textContent = "";
  try {
    const latest = storedRecords(records);
    const values = Object.fromEntries(new FormData(form));
    records = saveRecord(latest, tableName, values, selectedId);
  } catch (error) {
    formError.textContent = error.message;
    if (error.field) form.elements.namedItem(error.field)?.focus();
    return;
  }
  try {
    localStorage.setItem(storageKey, JSON.stringify(records));
    storageAvailable = true;
  } catch {
    storageAvailable = false;
  }
  const action = selectedId === null ? "added" : "updated";
  editor.close();
  search.value = "";
  renderRows();
  notice.textContent = storageAvailable
    ? "Record " + action + "."
    : "Record " + action + " for this session. Browser storage is unavailable.";
});

byId("search-form").addEventListener("submit", event => event.preventDefault());
search.addEventListener("input", renderRows);
byId("clear-search").addEventListener("click", () => {
  search.value = "";
  renderRows();
  search.focus();
});
byId("add-record").addEventListener("click", () => openEditor());
byId("cancel-edit").addEventListener("click", () => editor.close());
window.addEventListener("storage", event => {
  if (event.key === storageKey) {
    records = storedRecords(demoRecords());
    renderRows();
  }
});
for (const [name, table] of Object.entries(tables)) {
  const item = button(table.title, () => showTable(name));
  item.dataset.table = name;
  navigation.append(item);
}
records = storedRecords(records);
showTable(tableName);
