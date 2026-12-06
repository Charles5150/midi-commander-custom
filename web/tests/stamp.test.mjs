// The build stamp (stamp.mjs, build.js): every file the published page loads
// comes from the same build, so a browser never mixes a cached old file with
// new ones. Run from the repository root: node --test web/tests/
import { test } from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { stampHtml, stampModule, stampSite } from "../stamp.mjs";
import { BUILD, fresh } from "../build.js";

const web = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");

test("the page's script and style sheet carry the build", () => {
  const html = stampHtml(fs.readFileSync(path.join(web, "index.html"), "utf8"), "abc123");
  assert.match(html, /<script type="module" src="app\.js\?v=abc123"><\/script>/);
  assert.match(html, /href="style\.css\?v=abc123"/);
});

test("every import between the modules carries it", () => {
  assert.equal(stampModule('import { a } from "./py.js";\nconst m = await import("./sim.js");', "b1"),
    'import { a } from "./py.js?v=b1";\nconst m = await import("./sim.js?v=b1");');
  // Not the CDN's, which are versioned already
  assert.equal(stampModule('await import(PYODIDE + "pyodide.mjs")', "b1"), 'await import(PYODIDE + "pyodide.mjs")');
  for (const name of fs.readdirSync(web).filter((f) => f.endsWith(".js"))) {
    const text = fs.readFileSync(path.join(web, name), "utf8");
    const local = [...text.matchAll(/(?:\bfrom\s*|\bimport\s*\(\s*)["'](\.\/[^"']+)["']/g)].map((m) => m[1]);
    const stamped = stampModule(text, "b1");
    for (const file of local) assert.ok(stamped.includes(`${file}?v=b1`), `${name}: ${file}`);
  }
});

test("a site stamped in place", () => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "stamp-"));
  fs.writeFileSync(path.join(dir, "index.html"), '<script type="module" src="app.js"></script>');
  fs.writeFileSync(path.join(dir, "app.js"), 'import { Tools } from "./py.js";');
  fs.writeFileSync(path.join(dir, "webBridge.py"), 'from "./py.js"');
  stampSite(dir, "d00d");
  assert.equal(fs.readFileSync(path.join(dir, "app.js"), "utf8"), 'import { Tools } from "./py.js?v=d00d";');
  assert.match(fs.readFileSync(path.join(dir, "index.html"), "utf8"), /app\.js\?v=d00d/);
  assert.equal(fs.readFileSync(path.join(dir, "webBridge.py"), "utf8"), 'from "./py.js"');
  assert.throws(() => stampSite(dir, 'x" onload="y'));
  fs.rmSync(dir, { recursive: true });
});

test("files fetched later follow the build, or are checked without one", () => {
  assert.equal(BUILD, "");
  const [plain, plainOpts] = fresh("https://example.org/lib/configSchema.py");
  assert.equal(String(plain), "https://example.org/lib/configSchema.py");
  assert.deepEqual(plainOpts, { cache: "no-cache" });
  const [stamped, opts] = fresh("https://example.org/lib/configSchema.py", "abc123");
  assert.equal(String(stamped), "https://example.org/lib/configSchema.py?v=abc123");
  assert.deepEqual(opts, {});
});
