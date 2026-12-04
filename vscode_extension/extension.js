// Factory-A VS Code Extension v0.9.2 (Thin Shell)
// Drives the locally installed, licensed Factory-A Runtime — never bundles the engine inside VSIX.
const vscode = require("vscode");
const cp = require("child_process");
const path = require("path");
const fs = require("fs");

const DOWNLOAD_URL = "https://incott.dev/factory-a/";

let output;
let diagnostics;

function detectRuntimeHome(configured) {
  const candidates = [];
  if (configured) candidates.push(configured);
  if (process.env.FACTORY_A_HOME) candidates.push(process.env.FACTORY_A_HOME);
  if (process.env.LOCALAPPDATA) {
    candidates.push(path.join(process.env.LOCALAPPDATA, "Factory-A-Preview"));
  }
  if (process.env.ProgramFiles) {
    candidates.push(path.join(process.env.ProgramFiles, "Factory-A"));
  }
  candidates.push("C:\\Program Files\\Factory-A");
  for (const dir of candidates) {
    if (dir && fs.existsSync(path.join(dir, "mcp_server", "server.py"))) {
      return dir;
    }
  }
  return candidates[0] || "";
}

function detectPython(home, configured) {
  if (configured) return configured;
  if (home) {
    for (const rel of [
      path.join(".venv", "Scripts", "python.exe"),
      path.join("venv", "Scripts", "python.exe"),
      path.join(".venv", "bin", "python"),
      path.join("venv", "bin", "python"),
    ]) {
      const p = path.join(home, rel);
      if (fs.existsSync(p)) return p;
    }
  }
  return "python";
}

function cfg() {
  const c = vscode.workspace.getConfiguration("factory-a");
  const home = detectRuntimeHome(c.get("home") || "");
  const python = detectPython(home, c.get("pythonPath") || "");
  return {
    home,
    python,
    profile: c.get("profile") || "general",
  };
}

async function promptInstallRuntime(missingDetail) {
  const pick = await vscode.window.showWarningMessage(
    `Factory-A Runtime not found (${missingDetail}). Install the licensed Factory-A Runtime (60-Day Free Preview) or set 'factory-a.home'.`,
    "Download Runtime",
    "Open Settings"
  );
  if (pick === "Download Runtime") {
    vscode.env.openExternal(vscode.Uri.parse(DOWNLOAD_URL));
  } else if (pick === "Open Settings") {
    vscode.commands.executeCommand("workbench.action.openSettings", "factory-a.home");
  }
}

function targetFolder() {
  const ed = vscode.window.activeTextEditor;
  if (ed) {
    const wf = vscode.workspace.getWorkspaceFolder(ed.document.uri);
    if (wf) return wf.uri.fsPath;
  }
  const folders = vscode.workspace.workspaceFolders;
  return folders && folders.length ? folders[0].uri.fsPath : undefined;
}

function runGate(extraArgs, title) {
  return new Promise(async (resolve) => {
    const { home, python, profile } = cfg();
    const runGatePy = path.join(home, "run_gate.py");
    if (!home || !fs.existsSync(runGatePy)) {
      await promptInstallRuntime("run_gate.py missing");
      return resolve(-1);
    }
    const target = targetFolder();
    if (!target) {
      vscode.window.showErrorMessage("Factory-A: open a folder/workspace first.");
      return resolve(-1);
    }
    const args = ["-B", runGatePy, target, "--profile", profile, ...extraArgs];
    output.clear();
    output.show(true);
    output.appendLine(`[Factory-A v0.9.2] ${title}`);
    output.appendLine(`$ ${python} run_gate.py ${target} --profile ${profile} ${extraArgs.join(" ")}`);
    output.appendLine("");

    const env = Object.assign({}, process.env, {
      PYTHONIOENCODING: "utf-8",
      FACTORY_A_HOME: home,
    });
    const proc = cp.spawn(python, args, { cwd: home, env, shell: false });
    proc.stdout.on("data", (d) => output.append(d.toString()));
    proc.stderr.on("data", (d) => output.append(d.toString()));
    proc.on("error", (e) => {
      vscode.window.showErrorMessage(`Factory-A: failed to launch python (${e.message}).`);
      resolve(-1);
    });
    proc.on("close", (code) => resolve(code));
  });
}

function isFactoryModule(dir) {
  let found = false, count = 0;
  (function walk(d, depth) {
    if (found || depth > 4 || count > 1000) return;
    let entries;
    try { entries = fs.readdirSync(d, { withFileTypes: true }); } catch (e) { return; }
    for (const e of entries) {
      if (found) return;
      if (e.name === "node_modules" || e.name === "__pycache__" || e.name.startsWith(".")) continue;
      if (e.isDirectory()) { walk(path.join(d, e.name), depth + 1); continue; }
      count++;
      if (/GOLDEN_IO_LOCK/i.test(e.name) || /^test_.*\.py$/i.test(e.name) || /_test\.py$/i.test(e.name)) {
        found = true; return;
      }
    }
  })(dir, 0);
  return found;
}

async function verify() {
  const { home } = cfg();
  if (!home || !fs.existsSync(path.join(home, "stage_tests", "gate_runner.py"))) {
    await promptInstallRuntime("installed Runtime required");
    return;
  }
  const tgt = targetFolder();
  if (tgt && !isFactoryModule(tgt)) {
    const pick = await vscode.window.showWarningMessage(
      "Factory-A is spec-first: this folder has no Golden I/O spec or golden tests yet. Add the Master Guide first, then verify.",
      "Add Master Guide"
    );
    if (pick === "Add Master Guide") await setupMaster();
    return;
  }
  const code = await runGate([], "Verifying folder (full gate)…");
  if (code === 0) {
    vscode.window.showInformationMessage("✓ Factory-A: Verified — change passed the gate.");
  } else if (code === 3) {
    vscode.window.showWarningMessage(
      "Factory-A: active Free Preview or paid license required. Visit incott.dev/factory-a.",
      "Open incott.dev"
    ).then((p) => { if (p) vscode.env.openExternal(vscode.Uri.parse(DOWNLOAD_URL)); });
  } else if (code > 0) {
    vscode.window.showErrorMessage("✗ Factory-A: Blocked — see Factory-A output for why.");
  }
}

function runGateCapture(extraArgs) {
  return new Promise(async (resolve) => {
    const { home, python, profile } = cfg();
    const runGatePy = path.join(home, "run_gate.py");
    const target = targetFolder();
    if (!home || !fs.existsSync(runGatePy)) {
      await promptInstallRuntime("run_gate.py missing");
      return resolve({ code: -1, stdout: "", target });
    }
    if (!target) return resolve({ code: -1, stdout: "", target });
    const args = ["-B", runGatePy, target, "--profile", profile, ...extraArgs];
    const env = Object.assign({}, process.env, {
      PYTHONIOENCODING: "utf-8",
      FACTORY_A_HOME: home,
    });
    const proc = cp.spawn(python, args, { cwd: home, env, shell: false });
    let out = "";
    proc.stdout.on("data", (d) => (out += d.toString()));
    proc.on("error", () => resolve({ code: -1, stdout: "", target }));
    proc.on("close", (code) => resolve({ code, stdout: out, target }));
  });
}

async function checkHallucination() {
  diagnostics.clear();
  const { code, stdout, target } = await runGateCapture(["--halonly", "--json"]);
  if (code === -1) return;
  if (code === 3) {
    vscode.window.showWarningMessage("Factory-A: license check required — visit incott.dev/factory-a.");
    return;
  }
  let res;
  try {
    res = JSON.parse(stdout.trim());
  } catch (e) {
    vscode.window.showErrorMessage("Factory-A: could not parse gate output. See Factory-A output.");
    output.appendLine(stdout);
    return;
  }
  const byFile = new Map();
  for (const d of res.diagnostics || []) {
    const uri = vscode.Uri.file(path.join(target, d.file));
    const line = Math.max(0, (d.line || 1) - 1);
    const col = Math.max(0, d.col || 0);
    const len = d.name ? d.name.length : 1;
    const range = new vscode.Range(line, col, line, col + len);
    const diag = new vscode.Diagnostic(range, d.message, vscode.DiagnosticSeverity.Error);
    diag.source = "Factory-A";
    if (!byFile.has(uri.fsPath)) byFile.set(uri.fsPath, { uri, items: [] });
    byFile.get(uri.fsPath).items.push(diag);
  }
  for (const { uri, items } of byFile.values()) diagnostics.set(uri, items);

  const n = (res.diagnostics || []).length;
  if (res.status === "FAIL" && n > 0) {
    vscode.window.showErrorMessage(`✗ Factory-A: ${n} hallucinated name(s) — see Problems panel.`);
    vscode.commands.executeCommand("workbench.actions.view.problems");
  } else if (res.status === "PASS") {
    vscode.window.showInformationMessage("✓ Factory-A: No hallucinated names.");
  } else {
    vscode.window.showErrorMessage("Factory-A: check did not complete.");
  }
}

async function setupMaster() {
  const target = targetFolder();
  if (!target) {
    vscode.window.showErrorMessage("Factory-A: open a folder/workspace first.");
    return;
  }
  try {
    fs.copyFileSync(
      path.join(__dirname, "FACTORY_A_START_HERE.md"),
      path.join(target, "FACTORY_A_START_HERE.md")
    );
    if (fs.existsSync(path.join(__dirname, "assets", "factory_a_examples"))) {
      fs.cpSync(
        path.join(__dirname, "assets", "factory_a_examples"),
        path.join(target, "factory_a_examples"),
        { recursive: true }
      );
    }
  } catch (e) {
    vscode.window.showErrorMessage(`Factory-A: could not write files (${e.message}).`);
    return;
  }
  const msg = "Read FACTORY_A_START_HERE.md and act as my Factory-A Master.";
  await vscode.env.clipboard.writeText(msg);
  const doc = await vscode.workspace.openTextDocument(path.join(target, "FACTORY_A_START_HERE.md"));
  await vscode.window.showTextDocument(doc);
  vscode.window.showInformationMessage('Factory-A: Master guide added. Prompt copied to clipboard.');
}

async function showMcpSetup() {
  const { home } = cfg();
  const serverPath = home ? path.join(home, "mcp_server", "server.py") : "";
  const readmePath = home ? path.join(home, "mcp_server", "README.md") : "";
  if (!serverPath || !fs.existsSync(serverPath)) {
    await promptInstallRuntime("mcp_server/server.py missing");
    return;
  }
  try { await vscode.env.clipboard.writeText(serverPath); } catch (e) {}
  if (fs.existsSync(readmePath)) {
    const doc = await vscode.workspace.openTextDocument(readmePath);
    await vscode.window.showTextDocument(doc, { preview: false });
  }
  vscode.window.showInformationMessage(
    "Factory-A MCP: installed server.py path copied to clipboard for Claude Code / Codex / Cursor / Antigravity."
  );
}

function runGatePluginJson(codeSnippet, extraArgs) {
  return new Promise(async (resolve) => {
    const { home, python } = cfg();
    if (!home || !fs.existsSync(path.join(home, "gate_plugins", "checks.py"))) {
      await promptInstallRuntime("gate_plugins not installed in Runtime");
      return resolve({ ok: false, error: "RUNTIME_NOT_INSTALLED" });
    }
    const env = Object.assign({}, process.env, {
      PYTHONIOENCODING: "utf-8",
      PYTHONPATH: home,
    });
    const proc = cp.spawn(python, ["-B", "-c", codeSnippet, ...extraArgs], {
      cwd: home,
      env,
      shell: false,
    });
    let out = "";
    let err = "";
    proc.stdout.on("data", (d) => (out += d.toString()));
    proc.stderr.on("data", (d) => (err += d.toString()));
    proc.on("error", (e) => resolve({ ok: false, error: e.message }));
    proc.on("close", (code) => {
      try {
        resolve({ ok: code === 0, data: JSON.parse(out.trim()), err, code });
      } catch (e) {
        resolve({ ok: false, error: err || out || `exit ${code}` });
      }
    });
  });
}

async function discoverLanguages() {
  const target = targetFolder();
  if (!target) {
    vscode.window.showErrorMessage("Factory-A: open a folder/workspace first.");
    return;
  }
  output.clear();
  output.show(true);
  output.appendLine(`[Factory-A v0.9.2] Discovering languages & toolchains (read-only): ${target}`);
  const snippet =
    "import json, sys; from gate_plugins import discover; print(json.dumps(discover(sys.argv[1]), indent=2))";
  const res = await runGatePluginJson(snippet, [target]);
  if (!res.ok || !res.data) {
    if (res.error !== "RUNTIME_NOT_INSTALLED") {
      output.appendLine(`ERROR: ${res.error}`);
      vscode.window.showErrorMessage(`Factory-A Discovery failed: ${res.error}`);
    }
    return;
  }
  output.appendLine(JSON.stringify(res.data, null, 2));
  const projects = res.data.projects || [];
  const langs = new Set();
  for (const p of projects) {
    for (const l of p.languages || []) langs.add(l.language);
  }
  const summary = langs.size ? Array.from(langs).sort().join(", ") : "none detected";
  vscode.window.showInformationMessage(
    `Factory-A Discovery (${res.data.status}): ${projects.length} scope(s), languages: ${summary}`
  );
}

async function languageQualityCheck() {
  const target = targetFolder();
  if (!target) {
    vscode.window.showErrorMessage("Factory-A: open a folder/workspace first.");
    return;
  }
  const lang = await vscode.window.showQuickPick(
    ["javascript", "typescript", "python", "go", "rust", "c", "cpp", "sql", "json", "yaml"],
    { placeHolder: "Select language for quality check (LANGUAGE_QUALITY_ONLY)" }
  );
  if (!lang) return;
  const options = {};
  if (lang === "sql") {
    const dialect = await vscode.window.showQuickPick(
      ["sqlite"],
      { placeHolder: "Select explicit SQL dialect (required — never guessed)" }
    );
    if (!dialect) return;
    options.dialect = dialect;
  }
  output.clear();
  output.show(true);
  output.appendLine(`[Factory-A v0.9.2] Running ${lang} quality check (disposable copy): ${target}`);
  const snippet =
    "import json, sys; from gate_plugins import check; " +
    "print(json.dumps(check(sys.argv[1], sys.argv[2], json.loads(sys.argv[3])), indent=2))";
  const res = await runGatePluginJson(snippet, [target, lang, JSON.stringify(options)]);
  if (!res.ok || !res.data) {
    if (res.error !== "RUNTIME_NOT_INSTALLED") {
      output.appendLine(`ERROR: ${res.error}`);
      vscode.window.showErrorMessage(`Factory-A Quality Check error: ${res.error}`);
    }
    return;
  }
  output.appendLine(JSON.stringify(res.data, null, 2));
  const st = res.data.status;
  const rc = res.data.reason_code;
  if (st === "PASS") {
    vscode.window.showInformationMessage(`✓ Factory-A (${lang}): PASS (LANGUAGE_QUALITY_ONLY).`);
  } else {
    vscode.window.showWarningMessage(`✗ Factory-A (${lang}): ${st} (${rc}) — see output.`);
  }
}

async function openOnboarding() {
  const guide = path.join(__dirname, "ONBOARDING.md");
  if (fs.existsSync(guide)) {
    const doc = await vscode.workspace.openTextDocument(guide);
    await vscode.window.showTextDocument(doc, { preview: false });
  }
  const pick = await vscode.window.showInformationMessage(
    "Factory-A v0.9.2 — 60-Day Free Preview. Download the Runtime & lock $9.90/mo Founding Rate at incott.dev.",
    "Open incott.dev"
  );
  if (pick === "Open incott.dev") {
    vscode.env.openExternal(vscode.Uri.parse(DOWNLOAD_URL));
  }
}

function activate(context) {
  output = vscode.window.createOutputChannel("Factory-A");
  diagnostics = vscode.languages.createDiagnosticCollection("factory-a");
  context.subscriptions.push(
    output,
    diagnostics,
    vscode.commands.registerCommand("factory-a.discoverLanguages", discoverLanguages),
    vscode.commands.registerCommand("factory-a.languageQualityCheck", languageQualityCheck),
    vscode.commands.registerCommand("factory-a.verify", verify),
    vscode.commands.registerCommand("factory-a.checkHallucination", checkHallucination),
    vscode.commands.registerCommand("factory-a.setupMaster", setupMaster),
    vscode.commands.registerCommand("factory-a.showMcpSetup", showMcpSetup),
    vscode.commands.registerCommand("factory-a.openOnboarding", openOnboarding)
  );
}

function deactivate() {}

module.exports = { activate, deactivate };
