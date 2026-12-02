// Turns the single-page build (AEQUIV_NATIVE=1 vite build) into the folder the iOS and Android apps ship.
import { cpSync, existsSync, renameSync, rmSync } from "node:fs";

const from = ".output/public";
const to = "native-dist";
if (!existsSync(`${from}/_shell.html`)) {
  console.error(
    "No _shell.html in .output/public. Run the native build first: npm run build:native",
  );
  process.exit(1);
}
rmSync(to, { recursive: true, force: true });
cpSync(from, to, { recursive: true });
renameSync(`${to}/_shell.html`, `${to}/index.html`);
// Files that only make sense on a web host.
for (const f of ["_headers", "robots.txt"]) rmSync(`${to}/${f}`, { force: true });
console.log(`native-dist ready`);
