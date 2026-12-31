# Review a supplier remittance

## What it is

A remittance total can match several combinations of open invoices. This
example uses a fictional Workday Reports-as-a-Service (RaaS) snapshot to ask
which totals have exactly one combination. A unique sum is a lead for a
human reviewer. It cannot establish which invoices were settled.

## What's inside

- `sample.mjs` writes a synthetic report with thirteen supplier groups.
- `app.mjs` saves and checks one request with the generated First Worker client.
- `review.mjs` counts combinations in integer cents, stopping each count at
  two. It visits sums in descending order so an invoice is used at most once.
  The ten larger groups take over 100 million sum checks. A separate local
  process does this work so the caller can close and return.
- `review.test.mjs` checks exact cents, ambiguity and scope boundaries.

## How to use it

Use a fresh private copy on persistent local disk with Node.js 24.24+ on
24.x or 26.15.1+ on 26.x and npm. Installation downloads the dependency.
Everything else runs locally without a Workday tenant or API keys.

```sh
npm install --ignore-scripts
npm test
npm run setup
node sample.mjs
node app.mjs save
```

Expect `pending`. Close the terminal. Even if you lost the reply, return
to the same directory and run `node app.mjs check` before doing anything
else. It checks the saved ID, exact snapshot bytes and job definition.

If still pending and no worker is running, run the following once.

```sh
npm run work
node app.mjs check
```

Group A has one combination, INV-2 and INV-3. B has two invoices of the
same value, so the total is ambiguous. C has no match. Only unique results
include invoice references. Check again to read the saved report. After
an interruption, check first. Pending work may restart from the beginning.
On conflict or an unknown outcome, stop and recover the original directory,
including `first-job/` and `statement.json`.

## Before you deploy

This is a single-operator reference for synthetic data. It has no Workday
connection, posting action, banking data or payment recommendation.

`Report_Entry` is the RaaS collection. The following are **custom report
aliases** chosen for this example. An integration owner would need to map
and verify them against a complete, authorized snapshot.

- Each row has a distinct `Company_Code` and `Supplier_Code` pair, one
  `Remittance_Amount`, and `Currency_Code` equal to `USD`.
- `Open_Invoices_group` holds 1–64 eligible invoices for that pair.
  Each has an `Invoice_Ref` unique in its group and an `Open_Amount`.
  Codes and references use 1–32 ASCII letters, digits, underscores or hyphens.
- Both amounts are positive strings with exactly two decimal places,
  up to `2500.00`. No credits, partial applications, fees or FX. The report
  accepts 1–16 groups and the worker accepts up to 256 KiB of JSON.

Do not point this demo at production data. A shared app also needs access
checks for every save and read, private storage and a retention policy.
