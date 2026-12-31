import assert from "node:assert/strict";
import test from "node:test";
import { review } from "./review.mjs";

function entry(supplier, target, amounts) {
  return {
    Company_Code: "Demo", Supplier_Code: supplier,
    Currency_Code: "USD", Remittance_Amount: target,
    Open_Invoices_group: amounts.map((amount, index) => ({
      Invoice_Ref: "Item-" + index, Open_Amount: amount,
    })),
  };
}

test("isolate suppliers and count equal amounts with distinct references", () => {
  const { groups, reviewOnly } = review({ Report_Entry: [
    entry("A", "0.30", ["0.10", "0.20"]),
    entry("B", "0.20", ["0.20", "0.20"]),
    entry("C", "0.20", ["0.10"]),
    entry("D", "0.30", ["0.10", "0.20", "0.30"]),
  ] });
  assert.equal(reviewOnly, true);
  assert.deepEqual(groups.map(g => g.status), ["unique", "ambiguous", "no-match", "ambiguous"]);
  assert.deepEqual(groups[0].references, ["Item-0", "Item-1"]);
  assert.ok(groups.slice(1).every(g => !("references" in g)));
});

test("do not merge pools, reuse an invoice or round an amount", () => {
  const row = entry("A", "0.10", ["0.10"]);
  const reject = (...rows) => assert.throws(() => review({ Report_Entry: rows }));
  reject(row, row);
  reject({ ...row, Currency_Code: "EUR" });
  reject(entry("A", "0.10", ["0.101"]));
  reject(entry("A", "2500.01", ["0.10"]));
  reject({ ...row, Open_Invoices_group: [...row.Open_Invoices_group, ...row.Open_Invoices_group] });
});
