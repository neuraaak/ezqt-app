// Turn the static project tabs into a form that writes the files.
//
// Layouts, defaults and templates come from the JSON embedded in the page,
// generated from the shipped configuration by .scripts/dev/generate_docs_widgets.py.

// Same rules as _literal() in generate_docs_widgets.py: the result is valid in
// both Python and YAML.
function sourceLiteral(value) {
  if (typeof value !== "string") return String(value);
  return JSON.stringify(value).replace(
    /[\u007f-\u009f\u2028\u2029\ufeff\ufffe\uffff]/g,
    (character) => `\\u${character.charCodeAt(0).toString(16).padStart(4, "0")}`,
  );
}

// Same rules as render_files() in generate_docs_widgets.py.
function renderFiles(task, answers) {
  const values = { ...task.constants };
  for (const { name, value } of task.fields) {
    const answer = answers[name];
    values[name] = answer === undefined || answer === "" ? value : answer;
  }
  return task.files.map(({ lines }) =>
    lines
      .map((line) => line.replace(/\{(\w+)\}/g, (_, name) => sourceLiteral(values[name])))
      .concat("")
      .join("\n"),
  );
}

const SOURCE_WORDS = { def: "k", from: "k", if: "k", import: "k", None: "kc", true: "kc" };

function sourceTokenClass(token, next) {
  if (token.startsWith('"')) return "s2";
  if (/^\d/.test(token)) return "mi";
  if (next === ":") return "nt";
  return SOURCE_WORDS[token] ?? (next === "(" ? "nf" : "n");
}

// Write a file into <code>, coloured with the Pygments classes the theme
// already styles. Tokens present before and after the change keep their element.
function writeSource(code, source) {
  const kept = Map.groupBy(code.querySelectorAll("[data-token]"), (el) => el.textContent);
  const parts = [];
  let end = 0;
  for (const { 0: token, index } of source.matchAll(/"(?:[^"\\]|\\.)*"|\w+/g)) {
    const gap = source.slice(end, index);
    end = index + token.length;
    const span = kept.get(token)?.shift() ?? document.createElement("span");
    span.className = sourceTokenClass(token, source[end]);
    span.dataset.token = "";
    span.textContent = token;
    parts.push(gap, span);
  }
  // The theme lays out the children of <code> as one grid row each.
  const block = document.createElement("span");
  block.append(...parts, source.slice(end));
  code.replaceChildren(block);
}

// Same, with the tokens gliding to their new place and the new ones fading in.
function morphSource(code, source) {
  const before = new Map();
  for (const token of code.querySelectorAll("[data-token]")) {
    before.set(token, token.getBoundingClientRect());
  }
  writeSource(code, source);
  if (!before.size || matchMedia("(prefers-reduced-motion: reduce)").matches) return;

  for (const token of code.querySelectorAll("[data-token]")) {
    const from = before.get(token);
    const to = token.getBoundingClientRect();
    const start = from
      ? { transform: `translate(${from.x - to.x}px, ${from.y - to.y}px)` }
      : { opacity: 0 };
    token.animate([start, {}], { duration: 380, easing: "cubic-bezier(.2,.8,.2,1)" });
  }
}

function createChoices({ name, label, value, choices }) {
  const group = document.createElement("fieldset");
  const legend = document.createElement("legend");
  legend.textContent = label;
  const list = document.createElement("div");
  list.className = "ez-choices";
  choices.forEach((choice, index) => {
    const option = document.createElement("label");
    const radio = document.createElement("input");
    radio.type = "radio";
    radio.name = name;
    // The position, because a value can be a number.
    radio.value = index;
    radio.checked = choice.value === value;
    const text = document.createElement("span");
    text.textContent = choice.label;
    option.append(radio, text);
    if (choice.detail) {
      const detail = document.createElement("small");
      detail.textContent = choice.detail;
      text.append(detail);
    }
    list.append(option);
  });
  group.append(legend, list);
  return group;
}

function createField(field) {
  if (field.choices) return createChoices(field);
  const label = document.createElement("label");
  const text = document.createElement("span");
  text.textContent = field.label;
  const input = document.createElement("input");
  input.name = field.name;
  label.className = "ez-text";
  input.type = "text";
  input.value = field.value;
  input.placeholder = field.value;
  input.spellcheck = false;
  input.autocomplete = "off";
  label.append(text, input);
  return label;
}

function mountProjectGenerator(generator) {
  // document$ may emit again for a page that is already set up.
  if (generator.querySelector("form")) return;

  const tasks = JSON.parse(generator.querySelector("script").textContent);
  const result = generator.querySelector(".ez-generator__result");
  const codes = [...result.querySelectorAll("pre > code")];

  const form = document.createElement("form");
  const picker = createChoices({
    name: "task",
    label: "Which parts of the window do you want?",
    value: tasks[0].id,
    choices: tasks.map(({ id, label, detail }) => ({ value: id, label, detail })),
  });
  picker.className = "ez-generator__cases";
  const options = document.createElement("div");
  options.className = "ez-generator__options";
  const notes = document.createElement("p");
  notes.className = "ez-generator__notes";
  notes.setAttribute("role", "status");
  form.append(picker, options);
  result.append(notes);

  let task;

  function update(write) {
    const answers = {};
    for (const { name, choices } of task.fields) {
      const { value } = form.elements[name];
      answers[name] = choices ? choices[Number(value)].value : value;
    }
    renderFiles(task, answers).forEach((source, index) => write(codes[index], source));
    // Announced by screen readers, so only touched when it changes.
    if (notes.textContent !== task.note) notes.textContent = task.note;
  }

  function selectTask(write) {
    // An answer already given stays when the new layout asks for it too.
    const kept = new Map();
    for (const { name } of task?.fields ?? []) {
      kept.set(name, form.elements[name].value);
    }
    task = tasks[Number(form.elements.task.value)];
    options.replaceChildren(...task.fields.map(createField));
    for (const { name } of task.fields) {
      if (kept.has(name)) form.elements[name].value = kept.get(name);
    }
    update(write);
  }

  picker.addEventListener("change", () => selectTask(morphSource));
  options.addEventListener("input", ({ target }) =>
    update(target.type === "text" ? writeSource : morphSource),
  );
  form.addEventListener("submit", (event) => event.preventDefault());

  selectTask(writeSource);
  generator.querySelector(".ez-generator__static").hidden = true;
  generator.prepend(form);
  result.hidden = false;
}

document$.subscribe(() => {
  document.querySelectorAll(".ez-generator").forEach(mountProjectGenerator);
});
