const fs = require("node:fs");
const path = require("node:path");
const { spawnSync } = require("node:child_process");

const root = path.resolve(__dirname, "../..");
const frontend = path.join(root, "frontend");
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

const targets = [...files]
  .map((file) => path.resolve(root, file))
  .filter((file) => {
    const relative = path.relative(frontend, file);
    return relative && !relative.startsWith(`..${path.sep}`) && relative !== ".." &&
      !path.isAbsolute(relative) && /\.[cm]?[jt]sx?$/i.test(file) && fs.existsSync(file);
  });

if (targets.length > 0) {
  const eslint = path.join(frontend, "node_modules", "eslint", "bin", "eslint.js");
  const result = spawnSync(process.execPath, [eslint, "--no-warn-ignored", "--", ...targets], {
    cwd: frontend,
    stdio: "inherit",
  });
  if (result.error) throw result.error;
  process.exitCode = result.status ?? 1;
}
