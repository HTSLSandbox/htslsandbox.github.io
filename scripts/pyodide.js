
async function main(){
        const source = await (await fetch("HTSL.py")).text();
        let pyodide = await loadPyodide();
        await pyodide.loadPackage("micropip");
        await pyodide.pyimport("micropip").install("lark");
        const output = document.getElementById("output");
        pyodide.setStdout({batched: line => output.textContent += line + "\n"});

        let ns;
        document.getElementById("buildbutton").addEventListener("click", () => {
          output.textContent = "";
          ns = pyodide.toPy({__name__: "sandbox"});
          pyodide.runPython(source, {globals: ns});
          ns.set("code", window.editor.getValue());
          pyodide.runPython('load(code)', {globals: ns});
        });

        const box = document.getElementById("command");
        box.addEventListener("keydown", event => {
          if (event.key !== "Enter" || !ns) return;
          ns.set("line", box.value);
          pyodide.runPython(`
            it = iter([line])
            input = lambda prompt="": next(it)
            try:
              console()
            except StopIteration:
              pass
            `, {globals: ns});
              box.value = "";
          });
}
main();

// Script Saving

const SAVE_KEY = "htsl-script";
try {
  const saved = localStorage.getItem(SAVE_KEY);
  if (saved !== null) editor.setValue(saved);
} catch (e) {
  console.warn("Couldn't load saved script:", e);
}
editor.on("change", () => {
  try {
    localStorage.setItem(SAVE_KEY, editor.getValue());
  } catch (e) {
    console.warn("Couldn't save script:", e);
  }
});
