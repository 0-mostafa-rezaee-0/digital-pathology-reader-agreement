// Reads jobs as JSON on standard input, runs the browser code, and prints the answers.
import * as stats from "../web/stats.mjs";
import { buildTable, parseCells } from "../web/table.mjs";

let text = "";
for await (const part of process.stdin) text += part;
const answers = JSON.parse(text).map(({ call, args }) => {
  try {
    if (call === "analyzeText") {
      return stats.analyze(buildTable(parseCells(args[0])), args[1] ?? {});
    }
    if (call === "buildTable") return buildTable(parseCells(args[0]));
    return stats[call](...args);
  } catch (error) {
    return { error: error.message };
  }
});
process.stdout.write(JSON.stringify(answers));
