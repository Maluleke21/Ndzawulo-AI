const samples = [
  [
    "Team meeting",
    "The pilot is approved for Johannesburg. Thabo will send the contract by Friday. Lerato needs to confirm the venue tomorrow.",
  ],
  [
    "Voice note",
    "Okay, the demo went well. I'll update the slides tonight. Please book a follow-up call. The client liked the dashboard.",
  ],
  [
    "Launch email",
    "The launch is on hold. Urgent: Naledi must fix the checkout by 8 January 2027. Sipho to review the logs by 2027-01-06.",
  ],
];
const iso = (d) =>
  [
    d.getFullYear(),
    String(d.getMonth() + 1).padStart(2, "0"),
    String(d.getDate()).padStart(2, "0"),
  ].join("-");
// Browser interface
const $ = (id) => document.getElementById(id);
const esc = (s) =>
  String(s)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;");
let notes = [],
  filter = "Open",
  current;

let revision, committed;
const main = document.querySelector("main");
async function api(path, method = "GET", body) {
  const response = await fetch(path, {
    method,
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!response.ok)
    throw Error(
      response.status === 409
        ? "Newer edits exist. Reload this page before editing."
        : response.status === 422
          ? "Check the note, date and 300 sentence limit."
          : "Could not reach the notebook.",
    );
  return response.json();
}
async function load() {
  main.inert = true;
  try {
    const book = await api("/notebook");
    revision = book.revision;
    notes = book.notes;
    committed = JSON.stringify(notes);
    render();
    main.inert = false;
  } catch (e) {
    $("notice").textContent =
      "Notebook unavailable. Restart Python and reload.";
  }
}
$("base").value = iso(new Date());
samples.forEach(([name], i) => $("sample").add(new Option(name, i)));
$("sample").onchange = (e) => {
  if (e.target.value !== "") $("raw").value = samples[e.target.value][1];
  e.target.value = "";
};

async function save() {
  main.inert = true;
  try {
    const result = await api("/notebook", "PUT", { revision, notes });
    revision = result.revision;
    committed = JSON.stringify(notes);
    $("notice").textContent = "Saved to SQLite.";
    render();
    return true;
  } catch (e) {
    notes = JSON.parse(committed);
    render();
    $("notice").textContent = "Not saved. " + e.message;
    return false;
  } finally {
    main.inert = false;
  }
}
$("run").onclick = async () => {
  const raw = $("raw").value.trim(),
    base = $("base").value;
  if (!/\w/.test(raw) || !base)
    return ($("notice").textContent = "Enter notes and a valid date.");
  if (notes.some((n) => n.raw === raw && n.base === base))
    return ($("notice").textContent = "This note is already saved.");

  main.inert = true;
  try {
    const result = await api("/analyse", "POST", { raw, base });
    notes.unshift({ raw, base, ...result });
    filter = "Open";
    $("search").value = "";
    if (await save()) {
      $("raw").value = "";
      $("historyBox").firstElementChild.open = true;
    }
  } catch (e) {
    $("notice").textContent = e.message;
  } finally {
    main.inert = false;
  }
};
function edit(task) {
  current = task;
  for (const k of ["title", "owner", "due", "priority"])
    $(k).value = task?.[k] || (k === "priority" ? "Normal" : "");
  $("edit").showModal();
}
$("add").onclick = () => edit(null);
$("cancel").onclick = () => $("edit").close();
$("editor").onsubmit = (e) => {
  e.preventDefault();
  if (!$("title").value.trim()) return;
  const task = current || { done: false, source: "Manual entry" };
  for (const k of ["title", "owner", "due", "priority"])
    task[k] = $(k).value.trim();
  if (current) {
    const manual = notes.find((n) => !n.raw && n.tasks.includes(task));
    if (manual) manual.summary = task.title;
  }
  if (!current) {
    notes.unshift({
      raw: "",
      summary: task.title,
      base: iso(new Date()),
      tasks: [task],
    });
    filter = "Open";
    $("search").value = "";
  }
  $("edit").close();
  save();
};
$("search").oninput = render;
function render() {
  const today = iso(new Date()),
    all = notes.flatMap((n) => n.tasks),
    open = all.filter((t) => !t.done);
  const late = (t) => !t.done && t.due && t.due < today;
  $("stats").innerHTML = ["Open", "Overdue", "Done"]
    .map(
      (s, i) =>
        "<div><b>" +
        [open.length, open.filter(late).length, all.length - open.length][i] +
        "</b>" +
        s +
        "</div>",
    )
    .join("");
  $("historyBox").innerHTML =
    notes
      .map(
        (n, i) =>
          "<details><summary>" +
          esc(n.base) +
          " · " +
          n.tasks.length +
          " tasks<br>" +
          esc(n.summary) +
          "</summary><pre>" +
          esc(n.raw || "Manual task") +
          '</pre><button data-delete="' +
          i +
          '">Delete note and tasks</button></details>',
      )
      .join("") ||
    "<small>Your summaries and original notes will appear here.</small>";
  $("filters").innerHTML = ["Open", "Today", "Overdue", "High", "Done", "All"]
    .map(
      (f) =>
        '<button class="' +
        (f === filter ? "active" : "") +
        '">' +
        f +
        "</button>",
    )
    .join("");
  const query = $("search").value.toLowerCase();
  const visible = all.filter(
    (t) =>
      ({
        Open: !t.done,
        Today: !t.done && t.due === today,
        Overdue: late(t),
        High: !t.done && t.priority === "High",
        Done: t.done,
        All: true,
      })[filter] && (t.title + " " + t.owner).toLowerCase().includes(query),
  );
  visible.sort(
    (a, b) =>
      Number(a.done) - Number(b.done) ||
      Number(!!late(b)) - Number(!!late(a)) ||
      a.priority.localeCompare(b.priority) ||
      (a.due || "z").localeCompare(b.due || "z"),
  );
  $("list").innerHTML =
    visible
      .map(
        (t) =>
          '<article><label><input type="checkbox" ' +
          (t.done ? "checked" : "") +
          "> " +
          esc(t.title) +
          '</label><small class="' +
          (late(t) || t.priority === "High" ? "hot" : "") +
          '">' +
          esc(t.owner || "Unassigned") +
          " · " +
          esc(t.due || "No deadline") +
          " · " +
          t.priority +
          "</small><small>Source — " +
          esc(t.source) +
          "</small><button>Edit</button> <button>Remove</button></article>",
      )
      .join("") || "<p>No matching tasks. Try an example or add a task.</p>";
  Array.from($("list").children).forEach((row, i) => {
    const task = visible[i];
    if (!task) return;
    row.querySelector("input").onchange = () => {
      task.done = !task.done;
      save();
    };
    const [change, remove] = row.querySelectorAll("button");
    change.onclick = () => edit(task);
    remove.onclick = () => {
      if (confirm("Remove this task?")) {
        const note = notes.find((n) => n.tasks.includes(task));
        note.tasks.splice(note.tasks.indexOf(task), 1);
        if (!note.raw) notes.splice(notes.indexOf(note), 1);
        save();
      }
    };
  });
}
$("filters").onclick = (e) => {
  if (e.target.tagName === "BUTTON") {
    filter = e.target.textContent;
    render();
  }
};
$("historyBox").onclick = (e) => {
  if (
    e.target.tagName === "BUTTON" &&
    confirm("Delete the note and its tasks?")
  ) {
    notes.splice(+e.target.dataset.delete, 1);
    save();
  }
};
load();
