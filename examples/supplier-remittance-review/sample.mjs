import { writeFile } from "node:fs/promises";

// Fictional candidates only. Each supplier has its own pool of open invoices.
function entry(supplier, total, amounts) {
  return {
    Company_Code: "Demo",
    Supplier_Code: supplier,
    Currency_Code: "USD",
    Remittance_Amount: total,
    Open_Invoices_group: amounts.map((amount, i) => ({
      Invoice_Ref: "INV-" + (i + 1),
      Open_Amount: amount,
    })),
  };
}

const Report_Entry = [
  entry("A", "21.00", ["9.00", "10.00", "11.00"]),
  entry("B", "10.00", ["10.00", "10.00"]),
  entry("C", "20.00", ["10.00"]),
];
for (let i = 1; i <= 10; i++) {
  const amounts = Array.from({ length: 60 }, (_, j) => ((3000 + (i * 89 + j * 641) % 4000) / 100).toFixed(2));
  Report_Entry.push(entry("Batch-" + i, "2000.00", amounts));
}

await writeFile(new URL("./statement.json", import.meta.url), JSON.stringify({ Report_Entry }), {
  flag: "wx", mode: 0o600,
});
