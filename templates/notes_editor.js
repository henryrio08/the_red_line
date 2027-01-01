/* Notes stay local. Imported strings are data and are never inserted as HTML. */
"use strict";

function utcToday() {
  return new Date().toISOString().slice(0, 10);
}

function textLength(value) {
  return Array.from(value).length;
}

function trimNotesText(value, schema) {
  let start = 0, end = value.length;
  while (start < end && schema.trim_characters.includes(value[start])) start++;
  while (end > start && schema.trim_characters.includes(value[end - 1])) end--;
  return value.slice(start, end);
}

function hasExactFields(value, fields) {
  return value !== null && typeof value === "object" && !Array.isArray(value) &&
    Object.keys(value).length === fields.length && fields.every(key => Object.hasOwn(value, key));
}

function validCalendarDate(value, today) {
  if (typeof value !== "string" || !/^[0-9]{4}-[0-9]{2}-[0-9]{2}$/.test(value) || value < "0001-01-01" || value > today) return false;
  const date = new Date(value + "T00:00:00Z");
  return Number.isFinite(date.getTime()) && date.toISOString().slice(0, 10) === value;
}

function validateNotes(notes, context, today = utcToday()) {
  const schema = context.schema;
  const limits = schema.limits;
  const errors = [];
  if (!hasExactFields(notes, schema.fields)) return ["Notes must follow the evidence notes schema."];
  if (notes.format_version !== schema.format_version || notes.subject_taxkey !== context.subject_taxkey ||
      !Number.isInteger(notes.sales_year) || notes.sales_year !== context.sales_year) {
    errors.push("Notes belong to another subject, sales year, or format version.");
  }
  const boundedText = (value, limit) => typeof value === "string" && textLength(trimNotesText(value, schema)) > 0 && textLength(trimNotesText(value, schema)) <= limit;
  if (!boundedText(notes.purpose, limits.purpose)) errors.push(`Purpose needs 1–${limits.purpose} characters.`);
  if (!Array.isArray(notes.questions) || notes.questions.length > limits.questions ||
      !notes.questions.every(question => boundedText(question, limits.question))) errors.push(`Use up to ${limits.questions} nonempty questions, each within ${limits.question} characters.`);
  if (!Array.isArray(notes.observations) || notes.observations.length > limits.observations) {
    errors.push(`Use up to ${limits.observations} observations.`);
    return errors;
  }
  const allowed = new Set(context.parcels.map(parcel => parcel.taxkey));
  notes.observations.forEach((observation, index) => {
    const prefix = `Observation ${index + 1}: `;
    if (!hasExactFields(observation, schema.observation_fields)) {
      errors.push(prefix + "parcel, date, time context, reference, and statement are required.");
      return;
    }
    if (typeof observation.taxkey !== "string" || !allowed.has(observation.taxkey)) errors.push(prefix + "choose the subject or an included comparison.");
    if (!validCalendarDate(observation.observed_on, today)) errors.push(prefix + "use a real date no later than today (UTC).");
    if (typeof observation.time_context !== "string" || !schema.time_contexts.includes(observation.time_context)) errors.push(prefix + "choose the observation's time context.");
    if (!boundedText(observation.reference, limits.reference)) errors.push(prefix + `a source/document reference of 1–${limits.reference} characters is required.`);
    if (!boundedText(observation.statement, limits.statement)) errors.push(prefix + `a statement of 1–${limits.statement} characters is required.`);
  });
  return errors;
}

if (typeof module !== "undefined" && module.exports) {
  module.exports = {utcToday, textLength, trimNotesText, hasExactFields, validCalendarDate, validateNotes};
}

function validateDraft(notes, context) {
  const schema = context.schema;
  if (!hasExactFields(notes, schema.fields) || notes.format_version !== schema.format_version ||
      notes.subject_taxkey !== context.subject_taxkey || notes.sales_year !== context.sales_year) return ["Saved draft belongs to another editor context."];
  const allowed = new Set(context.parcels.map(parcel => parcel.taxkey));
  if (typeof notes.purpose !== "string" || !Array.isArray(notes.questions) || notes.questions.length > schema.limits.questions ||
      !notes.questions.every(question => typeof question === "string") || !Array.isArray(notes.observations) || notes.observations.length > schema.limits.observations) return ["Saved draft has an invalid form structure."];
  for (const observation of notes.observations) {
    if (!hasExactFields(observation, schema.observation_fields) || typeof observation.taxkey !== "string" || !allowed.has(observation.taxkey) ||
        typeof observation.observed_on !== "string" || (observation.observed_on !== "" && !validCalendarDate(observation.observed_on, "9999-12-31")) ||
        typeof observation.time_context !== "string" || (observation.time_context !== "" && !schema.time_contexts.includes(observation.time_context)) ||
        typeof observation.reference !== "string" || typeof observation.statement !== "string") return ["Saved draft contains an invalid observation."];
  }
  if (new TextEncoder().encode(JSON.stringify(notes)).length > 2 * 1024 * 1024) return ["Draft is too large; keep it at most 2 MiB."];
  return [];
}

class NotesEditor {
  constructor(context) {
    this.context = context;
    this.notes = structuredClone(context.initial_notes);
    this.kept = JSON.stringify(this.notes);
    this.keptKind = "initial";
    this.pending = null;
    this.importTicket = 0;
    this.message = document.getElementById("status");
    this.errors = document.getElementById("errors");
    this.bindActions();
    this.render();
    this.refreshDraftButtons();
    this.say("Ready. Add notes, import a notes file, or paste existing notes JSON.");
    window.addEventListener("beforeunload", event => {
      if (this.isDirty()) { event.preventDefault(); event.returnValue = ""; }
    });
  }

  isDirty() { return this.kept !== JSON.stringify(this.notes); }

  say(message) { this.message.textContent = message; }

  changed() {
    this.errors.replaceChildren();
    this.errors.hidden = true;
    document.getElementById("save-state").textContent = this.isDirty() ? "This form has unconfirmed changes. Save a browser draft or check the downloaded JSON before leaving." :
      this.keptKind === "draft" ? "This form matches your last saved browser draft. Download JSON for a portable copy." :
      this.keptKind === "import" ? "This form matches the imported notes copy." : "Starting notes are loaded. Save a browser draft as you work, or download JSON for a portable copy.";
    this.updateCount(document.getElementById("purpose"), this.notes.purpose, this.context.schema.limits.purpose);
  }

  showErrors(errors) {
    this.errors.replaceChildren();
    this.errors.hidden = errors.length === 0;
    if (errors.length) {
      const title = document.createElement("strong"); title.textContent = "Please review these fields:";
      const list = document.createElement("ul");
      errors.forEach(error => { const item = document.createElement("li"); item.textContent = error; list.append(item); });
      this.errors.append(title, list); this.errors.focus();
    }
    return errors.length === 0;
  }

  bindActions() {
    document.getElementById("purpose").addEventListener("input", event => { this.notes.purpose = event.target.value; this.changed(); });
    document.getElementById("add-observation").addEventListener("click", () => {
      if (this.notes.observations.length >= this.context.schema.limits.observations) return;
      this.notes.observations.push({taxkey: this.context.subject_taxkey, observed_on: "", time_context: "", reference: "", statement: ""});
      this.render(); this.changed(); document.getElementById(`observation-${this.notes.observations.length - 1}-observed_on`).focus();
    });
    document.getElementById("add-question").addEventListener("click", () => {
      if (this.notes.questions.length >= this.context.schema.limits.questions) return;
      this.notes.questions.push(""); this.render(); this.changed(); document.getElementById(`question-${this.notes.questions.length - 1}`).focus();
    });
    document.getElementById("check-notes").addEventListener("click", () => {
      if (this.showErrors(validateNotes(this.notes, this.context))) this.say("Ready to download. Supplied observations remain unverified.");
    });
    document.getElementById("download-notes").addEventListener("click", () => this.downloadNotes());
    document.getElementById("import-notes").addEventListener("change", event => {
      const file = event.target.files[0]; event.target.value = "";
      if (file) this.importNotes(file);
    });
    document.getElementById("import-pasted-notes").addEventListener("click", () => {
      this.importPasted(document.getElementById("pasted-notes").value);
    });
    document.getElementById("save-draft").addEventListener("click", () => this.saveDraft());
    document.getElementById("restore-draft").addEventListener("click", () => this.restoreDraft());
    document.getElementById("delete-draft").addEventListener("click", () => this.deleteDraft());
    document.getElementById("replace-form").addEventListener("click", () => {
      if (this.pending) this.applyReplacement(this.pending.notes, this.pending.label, this.pending.kind);
    });
    document.getElementById("keep-editing").addEventListener("click", () => {
      this.pending = null; document.getElementById("replacement").hidden = true;
      document.getElementById("purpose").focus(); this.say("Current form kept.");
    });
  }

  updateCount(element, value, limit) {
    const count = textLength(trimNotesText(value, this.context.schema));
    const counter = document.getElementById(element.id + "-count");
    const excess = count - limit;
    counter.textContent = `${count.toLocaleString()} of ${limit.toLocaleString()} characters` + (excess > 0 ? ` · ${excess.toLocaleString()} over the limit` : "");
    counter.classList.toggle("over-limit", excess > 0);
    if (excess > 0) element.setAttribute("aria-invalid", "true");
    else element.removeAttribute("aria-invalid");
  }

  field(parent, labelText, id, element, value, handler, options = {}) {
    const wrapper = document.createElement("div"); wrapper.className = "field" + (options.wide ? " field-wide" : "");
    const label = document.createElement("label"); label.htmlFor = id; label.textContent = labelText;
    element.id = id; element.value = value; element.setAttribute("aria-required", "true");
    element.addEventListener("input", event => {
      handler(event.target.value);
      if (options.limit) this.updateCount(element, event.target.value, options.limit);
      this.changed();
    });
    wrapper.append(label, element); parent.append(wrapper);
    const descriptions = [];
    if (options.hint) {
      const hint = document.createElement("p"); hint.id = id + "-hint"; hint.className = "field-hint";
      hint.textContent = options.hint; wrapper.append(hint); descriptions.push(hint.id);
    }
    if (options.limit) {
      const counter = document.createElement("p"); counter.id = id + "-count"; counter.className = "field-count";
      wrapper.append(counter); descriptions.push(counter.id); this.updateCount(element, value, options.limit);
    }
    if (descriptions.length) element.setAttribute("aria-describedby", descriptions.join(" "));
  }

  render() {
    document.getElementById("purpose").value = this.notes.purpose;
    const observations = document.getElementById("observations"); observations.replaceChildren();
    if (!this.notes.observations.length) {
      const empty = document.createElement("p"); empty.className = "empty-state";
      empty.textContent = "No observations yet. Add one when you have a dated, attributable source. You can also keep notes with just a purpose and questions."; observations.append(empty);
    }
    this.notes.observations.forEach((observation, index) => {
      const box = document.createElement("fieldset"); box.className = "observation";
      const legend = document.createElement("legend"); legend.textContent = `Observation ${index + 1} · unverified`; box.append(legend);
      observations.append(box);
      const metadata = document.createElement("div"); metadata.className = "observation-grid"; box.append(metadata);
      const parcels = document.createElement("select");
      this.context.parcels.forEach(parcel => { const option = document.createElement("option"); option.value = parcel.taxkey; option.textContent = parcel.label; parcels.append(option); });
      this.field(metadata, "Parcel", `observation-${index}-taxkey`, parcels, observation.taxkey, value => { observation.taxkey = value; },
        {wide:true, hint:"Choose the subject or one of this report's included comparison homes."});
      const date = document.createElement("input"); date.type = "date"; date.max = utcToday();
      this.field(metadata, "Observation date (no later than today, UTC)", `observation-${index}-observed_on`, date, observation.observed_on, value => { observation.observed_on = value; });
      const contexts = document.createElement("select");
      [["", "Choose time context"], ["at_sale", "Near the sale — as supplied"], ["current", "Current observation — as supplied"], ["other", "Other time context — as supplied"]].forEach(([value, label]) => {
        const option = document.createElement("option"); option.value = value; option.textContent = label; contexts.append(option);
      });
      this.field(metadata, "Time context", `observation-${index}-time_context`, contexts, observation.time_context, value => { observation.time_context = value; },
        {hint:"Say whether the observation concerns the sale period, the present, or another time."});
      const reference = document.createElement("textarea"); reference.rows = 2;
      this.field(box, `Source URL or document/page reference (up to ${this.context.schema.limits.reference} characters)`, `observation-${index}-reference`, reference, observation.reference, value => { observation.reference = value; },
        {limit:this.context.schema.limits.reference, hint:"Identify the source and page or record number where available. References stay text and are not opened."});
      const statement = document.createElement("textarea"); statement.rows = 4;
      this.field(box, `Your observation (up to ${this.context.schema.limits.statement} characters)`, `observation-${index}-statement`, statement, observation.statement, value => { observation.statement = value; },
        {limit:this.context.schema.limits.statement, hint:"Describe what the source supports, its date, and anything still uncertain. Supplied observations remain unverified."});
      const remove = document.createElement("button"); remove.type = "button"; remove.textContent = `Remove observation ${index + 1}`;
      remove.addEventListener("click", () => { this.notes.observations.splice(index, 1); this.render(); this.changed(); document.getElementById("add-observation").focus(); });
      box.append(remove);
    });
    const questions = document.getElementById("questions"); questions.replaceChildren();
    if (!this.notes.questions.length) {
      const empty = document.createElement("p"); empty.className = "empty-state";
      empty.textContent = "No questions yet. Add an open question you want a reviewer to investigate, or leave this section empty."; questions.append(empty);
    }
    this.notes.questions.forEach((question, index) => {
      const row = document.createElement("div"); row.className = "question";
      questions.append(row);
      const input = document.createElement("textarea"); input.rows = 2;
      this.field(row, `Question ${index + 1} (up to ${this.context.schema.limits.question} characters)`, `question-${index}`, input, question, value => { this.notes.questions[index] = value; },
        {limit:this.context.schema.limits.question});
      const remove = document.createElement("button"); remove.type = "button"; remove.textContent = `Remove question ${index + 1}`;
      remove.addEventListener("click", () => { this.notes.questions.splice(index, 1); this.render(); this.changed(); document.getElementById("add-question").focus(); });
      row.append(remove);
    });
    document.getElementById("observation-count").textContent = `${this.notes.observations.length} of ${this.context.schema.limits.observations} observations`;
    document.getElementById("question-count").textContent = `${this.notes.questions.length} of ${this.context.schema.limits.questions} questions`;
    document.getElementById("add-observation").disabled = this.notes.observations.length >= this.context.schema.limits.observations;
    document.getElementById("add-question").disabled = this.notes.questions.length >= this.context.schema.limits.questions;
    this.changed();
  }

  downloadNotes() {
    if (!this.showErrors(validateNotes(this.notes, this.context))) return;
    const raw = JSON.stringify(this.notes, null, 2) + "\n";
    const blob = new Blob([raw], {type: "application/json;charset=utf-8"});
    if (blob.size > 2 * 1024 * 1024) { this.showErrors(["Notes are too large. Keep the JSON at most 2 MiB."]); return; }
    let url, link;
    try {
      url = URL.createObjectURL(blob);
      link = document.createElement("a"); link.href = url; link.download = this.context.download_filename;
      document.body.append(link); link.click(); this.changed();
      this.say("Download requested. Check the saved JSON file. The leave-page warning stays active for edits because this page cannot confirm the save completed.");
    } catch (error) {
      this.showErrors(["The download could not start. Your form is unchanged. " + error.message]);
      this.say("Download could not start; current form kept.");
    } finally {
      if (link) link.remove();
      if (url) window.setTimeout(() => URL.revokeObjectURL(url), 1000);
    }
  }

  importPasted(raw) {
    const blob = new Blob([raw], {type: "application/json;charset=utf-8"});
    return this.importNotes({name: "pasted JSON", size: blob.size, arrayBuffer: () => blob.arrayBuffer()});
  }

  async importNotes(file) {
    const ticket = ++this.importTicket;
    const startedNotes = JSON.stringify(this.notes);
    this.pending = null; document.getElementById("replacement").hidden = true;
    try {
      if (file.size > 2 * 1024 * 1024) throw new Error("Notes files must be at most 2 MiB.");
      const raw = new TextDecoder("utf-8", {fatal: true}).decode(await file.arrayBuffer());
      const incoming = JSON.parse(raw);
      if (ticket !== this.importTicket) return;
      const errors = validateNotes(incoming, this.context);
      if (!this.showErrors(errors)) { this.say("Import rejected; current form kept."); return; }
      this.proposeReplacement(incoming, `Imported ${file.name}`, "import", startedNotes !== JSON.stringify(this.notes));
    } catch (error) {
      if (ticket !== this.importTicket) return;
      this.showErrors(["Could not import valid notes JSON. " + error.message]); this.say("Import rejected; current form kept.");
    }
  }

  proposeReplacement(notes, label, kind = "import", forceChoice = false) {
    if (this.isDirty() || forceChoice) {
      this.pending = {notes: structuredClone(notes), label, kind};
      document.getElementById("replacement-label").textContent = `${label} is ready. Replace the edited form or keep editing?`;
      document.getElementById("replacement").hidden = false;
      document.getElementById("keep-editing").focus();
    } else this.applyReplacement(notes, label, kind);
  }

  applyReplacement(notes, label, kind) {
    this.importTicket++;
    this.notes = structuredClone(notes); this.kept = JSON.stringify(this.notes); this.keptKind = kind;
    this.pending = null; document.getElementById("replacement").hidden = true; this.render(); this.say(label + " loaded. Observations remain unverified.");
    document.getElementById("purpose").focus();
  }

  refreshDraftButtons() {
    try {
      const exists = window.localStorage.getItem(this.context.storage_key) !== null;
      document.getElementById("save-draft").disabled = false;
      document.getElementById("restore-draft").disabled = !exists;
      document.getElementById("delete-draft").disabled = !exists;
      document.getElementById("draft-state").textContent = exists ? "A draft is available for this report and parcel set. It is not loaded automatically." : "No browser draft for this report and parcel set.";
    } catch (error) {
      ["save-draft", "restore-draft", "delete-draft"].forEach(id => { document.getElementById(id).disabled = true; });
      document.getElementById("draft-state").textContent = "Browser storage is unavailable here. Download/import JSON to keep your notes.";
    }
  }

  saveDraft() {
    if (!this.showErrors(validateDraft(this.notes, this.context))) return;
    try {
      window.localStorage.setItem(this.context.storage_key, JSON.stringify({format_version: 1, context_id: this.context.context_id, saved_at_utc: new Date().toISOString(), notes: this.notes}));
      this.kept = JSON.stringify(this.notes); this.keptKind = "draft"; this.changed(); this.refreshDraftButtons();
      this.say("Browser draft saved, including unfinished fields. Check notes before downloading for a packet.");
    } catch (error) { this.say("Draft could not be saved; current form kept. Download validated JSON to keep a portable copy."); }
  }

  restoreDraft() {
    this.importTicket++;
    this.pending = null; document.getElementById("replacement").hidden = true;
    try {
      const raw = window.localStorage.getItem(this.context.storage_key);
      if (raw === null) throw new Error("No saved draft is available.");
      if (new TextEncoder().encode(raw).length > 2 * 1024 * 1024 + 2048) throw new Error("Saved draft is too large.");
      const draft = JSON.parse(raw);
      if (!draft || draft.format_version !== 1 || draft.context_id !== this.context.context_id) throw new Error("Saved draft belongs to another context.");
      if (!this.showErrors(validateDraft(draft.notes, this.context))) { this.say("Draft rejected; current form kept."); return; }
      this.proposeReplacement(draft.notes, "Saved browser draft", "draft");
    } catch (error) { this.say("Draft could not be restored; current form kept. " + error.message); }
  }

  deleteDraft() {
    try {
      window.localStorage.removeItem(this.context.storage_key);
      if (this.keptKind === "draft") this.kept = null;
      this.changed(); this.refreshDraftButtons(); this.say("Browser draft deleted. The current form is unchanged.");
    } catch (error) { this.say("Draft could not be deleted; current form kept."); }
  }
}

if (typeof module !== "undefined" && module.exports) module.exports = {...module.exports, validateDraft, NotesEditor};
if (typeof document !== "undefined") {
  try { new NotesEditor(JSON.parse(document.getElementById("notes-context").textContent)); }
  catch (error) { document.getElementById("status").textContent = "The editor could not start. Rebuild it from a checked property report."; }
}
