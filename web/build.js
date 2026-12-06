// Which build of the page this is, so every file it loads comes from the same
// one. The Pages workflow (stamp.mjs) puts ?v=<commit> on app.js, style.css
// and every import between the modules; this module reads it back and puts it
// on the files fetched after: the Python, the demo, the templates and the
// simulated pedal. Without a stamp, in the repository, the browser checks
// each of them with the server instead, so a cached old one is never mixed in.

export const BUILD = new URL(import.meta.url).searchParams.get("v") || "";

// [url, fetch options] for a file that has to match this build
export function fresh(url, build = BUILD) {
  const u = new URL(url);
  if (build) {
    u.searchParams.set("v", build);
    return [u, {}];
  }
  return [u, { cache: "no-cache" }];
}
