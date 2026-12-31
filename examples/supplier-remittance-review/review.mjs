// Local analysis only. The names here are aliases on our custom RaaS report.
function check(ok) {
  if (!ok) throw new Error("Invalid or duplicate entry in the review snapshot");
}

function label(value) {
  check(typeof value === "string" && /^[A-Za-z0-9_-]{1,32}$/.test(value));
  return value;
}

function cents(value) {
  check(typeof value === "string" && /^(0|[1-9][0-9]{0,3})\.[0-9]{2}$/.test(value));
  const amount = Number(value.replace(".", ""));
  check(amount > 0 && amount <= 250_000);
  return amount;
}

function inspect(row) {
  const target = cents(row.Remittance_Amount);
  const lines = row.Open_Invoices_group;
  check(Array.isArray(lines) && lines.length >= 1 && lines.length <= 64);
  const ids = lines.map(line => label(line.Invoice_Ref));
  check(new Set(ids).size === ids.length);
  const amounts = lines.map(line => cents(line.Open_Amount));

  // Count subsets up to two. Descending sums keep a line from matching twice.
  // Record the first path only and reveal it only for a unique combination.
  const ways = new Uint8Array(target + 1);
  const last = new Uint8Array(target + 1);
  ways[0] = 1;
  for (const [i, amount] of amounts.entries()) {
    for (let sum = target; sum >= amount; sum--) {
      const add = ways[sum - amount];
      if (!add) continue;
      if (!ways[sum]) last[sum] = i;
      ways[sum] = Math.min(2, ways[sum] + add);
    }
  }

  if (!ways[target]) return { status: "no-match" };
  if (ways[target] > 1) return { status: "ambiguous" };
  const references = [];
  for (let sum = target; sum > 0; sum -= amounts[last[sum]]) {
    references.push(ids[last[sum]]);
  }
  return { status: "unique", references: references.reverse() };
}

export function review({ Report_Entry: rows }) {
  check(Array.isArray(rows) && rows.length >= 1 && rows.length <= 16);
  const seen = new Set();
  const groups = rows.map(row => {
    const company = label(row.Company_Code);
    const supplier = label(row.Supplier_Code);
    const key = company + "/" + supplier;
    check(row.Currency_Code === "USD" && !seen.has(key));
    seen.add(key);
    return { company, supplier, ...inspect(row) };
  });
  return { reviewOnly: true, groups };
}
