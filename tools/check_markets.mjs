// Proves that the packed MARKETS in index.html decode to exactly the original data.
// Usage: node tools/check_markets.mjs index.html original.json
import { readFileSync } from "node:fs";
import { isDeepStrictEqual } from "node:util";

const [page, original] = process.argv.slice(2);
const html = readFileSync(page, "utf8");
const fn = html.match(/^function unpackMarkets[\s\S]*?^}$/m)[0];
const line = html.split("\n").find((l) => l.startsWith("const MARKETS = unpackMarkets("));
const decoded = new Function(`${fn}\n${line.replace("const MARKETS = ", "return ")}`)();
const expected = JSON.parse(readFileSync(original, "utf8"));
// JSON keeps 13117500.0 and 13117500 apart only as text; in JS both are the same number.
if (!isDeepStrictEqual(decoded, expected)) {
  for (const id of Object.keys(expected)) {
    if (!isDeepStrictEqual(decoded[id], expected[id])) console.error(`differs: ${id}`);
  }
  process.exit(1);
}
console.log(`ok: ${Object.keys(expected).length} markets decode to identical values`);
