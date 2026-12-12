// Tests for the README index tables. Run with:
//   node --test scripts/validate-examples.test.mjs scripts/audit/hub-rules.test.mjs
import { test } from "node:test";
import assert from "node:assert/strict";
import { rowsFor, tableRows, tablesInSync, validateAll, withFreshTable } from "./validate-examples.mjs";

const EMPTY = [
  "# Hub",
  "<!-- catalog:start -->",
  "<!-- catalog:end -->",
  "<!-- examples:start -->",
  "<!-- examples:end -->",
  ""
].join("\n");

const entry = (id, description, sectionMarkers = "examples") => ({
  id,
  sectionMarkers,
  path: `${sectionMarkers}/${id}`,
  title: id,
  description,
  type: "Extend App"
});

function written(entries) {
  let readme = EMPTY;
  for (const markers of ["catalog", "examples"]) readme = withFreshTable(readme, entries, markers);
  return readme;
}

test("a freshly written table is in sync", () => {
  const entries = [entry("one", "First example."), entry("two", "Second example.", "catalog")];
  const readme = written(entries);
  assert.equal(tablesInSync(entries, readme), true);
  assert.deepEqual(tableRows(readme, "examples"), [["[`one`](examples/one)", "First example.", "Extend App"]]);
  assert.deepEqual(tableRows(readme, "catalog"), [["[`two`](catalog/two)", "Second example.", "Extend App"]]);
});

test("a pipe in a description is escaped and stays in one cell", () => {
  const entries = [entry("pipes", "Reads A | B and C|D.")];
  assert.deepEqual(rowsFor(entries, "examples"), [["[`pipes`](examples/pipes)", "Reads A \\| B and C\\|D.", "Extend App"]]);
  const readme = written(entries);
  assert.match(readme, /\| Reads A \\\| B and C\\\|D\. \| Extend App \|/);
  assert.equal(tableRows(readme, "examples")[0].length, 3);
});

test("writing a description with a pipe reaches a fixed point", () => {
  const entries = [entry("pipes", "Reads A | B pipes"), entry("plain", "No pipes here.")];
  const once = written(entries);
  assert.equal(tablesInSync(entries, once), true);
  let twice = once;
  for (const markers of ["catalog", "examples"]) twice = withFreshTable(twice, entries, markers);
  assert.equal(twice, once);
});

test("a stale table is still reported", () => {
  const readme = written([entry("one", "Old description.")]);
  assert.equal(tablesInSync([entry("one", "New description.")], readme), false);
  assert.equal(tablesInSync([entry("one", "Old description."), entry("two", "Added.")], readme), false);
});

test("a reflowed table still compares equal", () => {
  const entries = [entry("one", "First | example.")];
  const padded = written(entries).replace("| --- | --- | --- |", "| :------ | :---------- | :--- |").replace("| First", "|   First");
  assert.equal(tablesInSync(entries, padded), true);
});

test("the repository's own README tables are in sync", () => {
  const { errors, entries } = validateAll();
  assert.deepEqual(errors, []);
  entries.sort((a, b) => a.title.localeCompare(b.title));
  assert.equal(tablesInSync(entries), true);
});
