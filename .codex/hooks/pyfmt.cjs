const fs = require("node:fs");
const path = require("node:path");
const { spawnSync } = require("node:child_process");

const root = path.resolve(__dirname, "../..");
const backend = path.join(root, "backend");
const input = JSON.parse(fs.readFileSync(0, "utf8"));
const toolInput = input.tool_input ?? {};
const files = new Set();

if (typeof toolInput.file_path === "string") {
  files.add(toolInput.file_path);
}
if (typeof toolInput.command === "string") {
  for (const match of toolInput.command.matchAll(/^\*\*\* (?:Add File|Update File|Move to): (.+)$/gm)) {
    files.add(match[1].trim());
  }
}

const targets = [...files].map((file) => path.resolve(root, file)).filter((file) => {
  const relative = path.relative(backend, file);
  return relative && relative !== ".." && !relative.startsWith(`..${path.sep}`) &&
    !path.isAbsolute(relative) && /\.py$/i.test(file) && fs.existsSync(file);
});

if (targets.length > 0) {
  for (const args of [["check", "--fix"], ["format"]]) {
    const result = spawnSync("uv", ["run", "ruff", ...args, "--", ...targets], {
      cwd: backend,
      stdio: ["ignore", "pipe", "pipe"],
      encoding: "utf8",
    });
    if (result.stdout) process.stderr.write(result.stdout);
    if (result.stderr) process.stderr.write(result.stderr);
    if (result.error) throw result.error;
    if (result.status !== 0) process.exitCode = result.status ?? 1;
  }
}
