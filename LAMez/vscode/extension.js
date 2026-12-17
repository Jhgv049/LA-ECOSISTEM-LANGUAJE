// LAMez UI para VS Code: ejecutar el archivo actual con LAMez. Licencia MIT, Jhgv049.
const vscode = require("vscode");
const path = require("path");

function lanzar(orden) {
  const editor = vscode.window.activeTextEditor;
  if (!editor) {
    vscode.window.showWarningMessage("Abre un archivo .html, .py o .cpp primero.");
    return;
  }
  const doc = editor.document;
  doc.save().then(() => {
    const archivo = doc.fileName;
    let terminal = vscode.window.terminals.find((t) => t.name === "LAMez");
    if (!terminal) terminal = vscode.window.createTerminal({ name: "LAMez", cwd: path.dirname(archivo) });
    terminal.show();
    const comillas = '"' + archivo.replace(/"/g, '\\"') + '"';
    terminal.sendText("python -m lamez " + orden + " " + comillas);
  });
}

function activate(context) {
  context.subscriptions.push(
    vscode.commands.registerCommand("lamez.run", () => lanzar("run")),
    vscode.commands.registerCommand("lamez.web", () => lanzar("web"))
  );
}

function deactivate() {}

module.exports = { activate, deactivate };
