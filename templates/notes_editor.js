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
