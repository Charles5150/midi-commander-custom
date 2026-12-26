// The page's own scripts parse: app.js runs only in a browser, so no other
// test loads it, and a slip in it leaves the published page blank.
// Run from the repository root: node --test web/tests/
import { test } from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { execFileSync } from "node:child_process";
import { fileURLToPath } from "node:url";

const web = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");

for (const name of fs.readdirSync(web).filter((f) => f.endsWith(".js"))) {
  test(`${name} parses as a module`, () => {
    assert.doesNotThrow(() => execFileSync(process.execPath, ["--input-type=module", "--check"],
      { input: fs.readFileSync(path.join(web, name)), stdio: ["pipe", "pipe", "pipe"] }));
  });
}

// A name of the page's own hides the browser's for the whole module, without a
// word: a `history` here left shared links failing as they opened
const BROWSERS = ["history", "location", "navigator", "document", "window", "screen", "indexedDB", "crypto", "performance", "caches"];

for (const name of fs.readdirSync(web).filter((f) => f.endsWith(".js"))) {
  test(`${name} hides none of the browser's own names`, () => {
    const source = fs.readFileSync(path.join(web, name), "utf8");
    const own = [...source.matchAll(/^(?:export )?(?:const|let|var|class|(?:async )?function) (\w+)/gm)].map((m) => m[1]);
    assert.deepEqual(own.filter((n) => BROWSERS.includes(n)), []);
  });
}
