#!/usr/bin/env node
//
// Run a command with the project virtualenv.
//
// The npm scripts used to hardcode POSIX paths such as `../.venv/bin/python`,
// which do not exist on Windows. This wrapper picks the right interpreter for
// the current platform and runs it inside `backend/`.
//
//   node scripts/backend.mjs migrate
//   node scripts/backend.mjs seed_data
//   node scripts/backend.mjs runserver 0.0.0.0:8000
//   node scripts/backend.mjs pytest
//

import { spawn } from "node:child_process";
import { existsSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const ROOT = join(dirname(fileURLToPath(import.meta.url)), "..");
const IS_WINDOWS = process.platform === "win32";
const VENV = join(ROOT, ".venv");
const BACKEND = join(ROOT, "backend");

const MANAGE_COMMANDS = new Set([
  "migrate",
  "seed_data",
  "runserver",
  "shell",
  "createsuperuser",
  "makemigrations",
  "showmigrations",
  "check",
]);

function resolvePython() {
  const candidates = IS_WINDOWS
    ? [join(VENV, "Scripts", "python.exe"), join(VENV, "Scripts", "python")]
    : [join(VENV, "bin", "python"), join(VENV, "bin", "python3")];

  for (const candidate of candidates) {
    if (existsSync(candidate)) return candidate;
  }

  console.error(
    "No virtualenv found at .venv.\n" +
      "Create it first:\n" +
      (IS_WINDOWS
        ? "  powershell -ExecutionPolicy Bypass -File scripts\\setup-backend.ps1"
        : "  bash scripts/setup-backend.sh"),
  );
  process.exit(1);
}

const argv = process.argv.slice(2);
if (argv.length === 0) {
  console.error("Usage: node scripts/backend.mjs <command> [args...]");
  process.exit(1);
}

const [command, ...rest] = argv;

let commandArgs;
if (MANAGE_COMMANDS.has(command)) {
  commandArgs = ["manage.py", command, ...rest];
} else if (command === "pytest") {
  commandArgs = ["-m", "pytest", ...rest];
} else {
  commandArgs = [command, ...rest];
}

const child = spawn(resolvePython(), commandArgs, {
  cwd: BACKEND,
  stdio: "inherit",
  env: process.env,
});

child.on("exit", (code, signal) => {
  if (signal) process.kill(process.pid, signal);
  else process.exit(code ?? 0);
});
