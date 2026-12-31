import { readFile } from "node:fs/promises";
import { readJobResult, readJobStatusChecked, requestJobChecked } from "./first-job/client.mjs";

const [, , action, ...extra] = process.argv;
if (extra.length || !["save", "check"].includes(action)) {
  throw new Error("Use node app.mjs save or node app.mjs check");
}

const snapshot = await readFile(new URL("./statement.json", import.meta.url));
const lookup = action === "save" ? requestJobChecked : readJobStatusChecked;
const reply = await lookup("batch-1", snapshot);
if (!reply.ok) {
  process.stderr.write(reply.outcome + ". Stop and check the original folder and statement.\n");
  process.exitCode = 1;
} else if (reply.receipt.status === "pending") {
  process.stdout.write("pending\n");
} else {
  const result = await readJobResult(reply.receipt);
  if (!result.ok) throw new Error("Check the original worker and queue before continuing");
  process.stdout.write(JSON.stringify(result.value, null, 2) + "\n");
}
