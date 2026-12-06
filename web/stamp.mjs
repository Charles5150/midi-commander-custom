// Stamps a site put together from web/ with its build, for the Pages
// workflow: node web/stamp.mjs site <commit>. See build.js.
import { readFileSync, readdirSync, writeFileSync } from "node:fs";
import { join } from "node:path";

const IMPORT = /((?:\bfrom\s*|\bimport\s*\(\s*)["']\.\/[\w.-]+\.js)(["'])/g;

export function stampHtml(text, build) {
  return text.replace(/(src="app\.js|href="style\.css)"/g, `$1?v=${build}"`);
}

export function stampModule(text, build) {
  return text.replace(IMPORT, `$1?v=${build}$2`);
}

export function stampSite(dir, build) {
  if (!/^[\w.-]+$/.test(build)) throw new Error(`not a build name: ${build}`);
  for (const name of readdirSync(dir)) {
    const path = join(dir, name);
    if (name.endsWith(".html")) writeFileSync(path, stampHtml(readFileSync(path, "utf8"), build));
    else if (name.endsWith(".js")) writeFileSync(path, stampModule(readFileSync(path, "utf8"), build));
  }
}

if (import.meta.url === `file://${process.argv[1]}`) {
  const [dir, build] = process.argv.slice(2);
  if (!dir || !build) {
    console.error("usage: node stamp.mjs <site directory> <build>");
    process.exit(2);
  }
  stampSite(dir, build);
}
