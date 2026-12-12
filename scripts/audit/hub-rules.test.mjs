// Tests for the hub rules. Run with:
//   node --test scripts/validate-examples.test.mjs scripts/audit/hub-rules.test.mjs
import { test } from "node:test";
import assert from "node:assert/strict";
import { missingReadmeSections, periodLiterals, runHubRules, suggestKebabName } from "./hub-rules.mjs";

const labels = (headings) => missingReadmeSections(headings).map((s) => s.label);
const literals = (page) => periodLiterals(JSON.stringify(page, null, 2)).map((p) => p.literal);

test("kebab suggestion splits a run of capitals from the next word", () => {
  assert.equal(suggestKebabName("AWSBadgeGenerator"), "aws-badge-generator");
  assert.equal(suggestKebabName("createAWorkEvent"), "create-a-work-event");
  assert.equal(suggestKebabName("documentIntelligenceWithTheAIGateway"), "document-intelligence-with-the-ai-gateway");
  assert.equal(suggestKebabName("generateWQL"), "generate-wql");
});

test("kebab suggestion is unchanged for names it already handled", () => {
  assert.equal(suggestKebabName("ExpenseApprovals"), "expense-approvals");
  assert.equal(suggestKebabName("Promotion_Nomination"), "promotion-nomination");
  assert.equal(suggestKebabName("expense approvals"), "expense-approvals");
});

test("catalog folders are exempt from the kebab-case rule", () => {
  const ids = (dir) => runHubRules(dir).map((f) => f.rule_id);
  assert.ok(!ids({ path: "catalog/NotARealFolder", section: "catalog", name: "NotARealFolder" }).includes("HubFolderKebabCaseRule"));
  assert.ok(ids({ path: "examples/NotARealFolder", section: "examples", name: "NotARealFolder" }).includes("HubFolderKebabCaseRule"));
});

test('"Before you deploy" does not count as the usage section', () => {
  assert.deepEqual(labels(["What it is", "What's inside", "Before you deploy"]), ["How to use it"]);
  assert.deepEqual(labels(["What it is", "What's inside", "Before deploying"]), ["How to use it"]);
});

test("deploy and usage headings still count as the usage section", () => {
  for (const usage of ["How to use it", "Usage Instructions", "Deploy Instructions", "Manual Deploy (Alternative)", "Getting started", "Setup"]) {
    assert.deepEqual(labels(["What it is", "What's inside", usage, "Before you deploy"]), [], usage);
  }
});

test("a README with all four sections reports nothing, an empty one reports all four", () => {
  assert.deepEqual(labels(["What it is", "What's inside", "How to use it", "Before you deploy"]), []);
  assert.deepEqual(labels([]), ["What it is", "What's inside", "How to use it", "Before you deploy"]);
});

test("full dates and periods are flagged in any widget", () => {
  const page = { children: [
    { type: "date", value: "2026-03-31" },
    { type: "text", value: "2026-03" },
    { type: "dropdown", value: "2026-Q1" },
    { type: "hidden", value: "2026-H2" },
    { type: "currency", value: "FY26" },
    { type: "text", value: "FY2026" }
  ] };
  assert.deepEqual(literals(page), ["2026-03-31", "2026-03", "2026-Q1", "2026-H2", "FY26", "FY2026"]);
});

test("four digits in a currency or number widget are an amount, not a date", () => {
  const page = { children: [
    { type: "currency", label: "Amount", currencyCode: "USD", value: "5000" },
    { type: "currency", value: "2026" },
    { type: "number", value: "2000" },
    { value: "1234", type: "number" }
  ] };
  assert.deepEqual(literals(page), []);
});

test("four digits anywhere else are a year", () => {
  const page = { children: [
    { type: "dropdown", value: "2026" },
    { type: "hidden", value: "3027" },
    { type: "dropdown", values: [{ label: "This year", value: "2025" }] }
  ] };
  assert.deepEqual(literals(page), ["2026", "3027", "2025"]);
});

test("other values are never flagged", () => {
  const page = { children: [
    { type: "text", value: "100" },
    { type: "text", value: "12345" },
    { type: "currency", value: "1097.02" },
    { type: "text", value: "hello" },
    { type: "date", value: "<% date:getTodaysDate(null) %>" }
  ] };
  assert.deepEqual(literals(page), []);
});

test("braces and quotes inside strings do not confuse the widget lookup", () => {
  const page = { children: [
    { type: "currency", label: 'Total {gross} "net"', onChange: "<% if (a) { b(); } %>", value: "2026" },
    { type: "text", label: "} closing brace {", value: "2026" },
    { type: "section", children: [{ type: "number", value: "2026" }], value: "2027" }
  ] };
  assert.deepEqual(literals(page), ["2026", "2027"]);
});

test("the reported index points at the value", () => {
  const text = '{\n  "type": "text",\n  "value": "2026-Q1"\n}';
  assert.deepEqual(periodLiterals(text), [{ literal: "2026-Q1", index: text.indexOf('"value"') }]);
});
