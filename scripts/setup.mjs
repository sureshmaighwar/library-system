#!/usr/bin/env node
//
// Set up the Python environment for the Django backend.
//
// Picks the right helper for the platform: the bash script on macOS and
// Linux, the PowerShell script on Windows.
//
//   npm run backend:setup
//

import { spawn } from "node:child_process";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const ROOT = join(dirname(fileURLToPath(import.meta.url)), "..");
const IS_WINDOWS = process.platform === "win32";

const command = IS_WINDOWS ? "powershell" : "bash";
const args = IS_WINDOWS
  ? ["-ExecutionPolicy", "Bypass", "-File", join(ROOT, "scripts", "setup-backend.ps1")]
  : [join(ROOT, "scripts", "setup-backend.sh")];

const child = spawn(command, args, { cwd: ROOT, stdio: "inherit" });

child.on("exit", (code, signal) => {
  if (signal) process.kill(process.pid, signal);
  else process.exit(code ?? 0);
});
