import { existsSync } from "node:fs";
import { spawnSync } from "node:child_process";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const rootDir = path.resolve(__dirname, "..");
const backendDir = path.join(rootDir, "backend");

function findPython() {
  const candidates = [
    path.join(backendDir, ".venv", "Scripts", "python.exe"),
    path.join(backendDir, ".venv", "bin", "python"),
  ];
  for (const candidate of candidates) {
    if (existsSync(candidate)) {
      return candidate;
    }
  }
  return process.platform === "win32" ? "python" : "python3";
}

const args = process.argv.slice(2);
if (args.length === 0) {
  console.error("Usage: node scripts/backend.mjs <module-args...>");
  process.exit(1);
}

const python = findPython();

if (args[0] === "dev-placeholder") {
  console.log(
    "Backend dev server arrives in Phase 2 (backend/dev_server.py)."
  );
  process.exit(0);
}

const result = spawnSync(python, args, {
  cwd: backendDir,
  stdio: "inherit",
});

process.exit(result.status ?? 1);
