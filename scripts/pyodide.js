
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
          pyodide.runPython(source, {globals: ns});
          ns.set("code", window.editor.getValue());
          pyodide.runPython('load(code); call_container("function", "main")', {globals: ns});
        });
          const box = document.getElementById("command");
          box.addEventListener("keydown", event => {
            if (event.key !== "Enter" || !ns) return;
            output.textContent = "";
            ns = pyodide.toPy({__name__: "sandbox"});
            pyodide.runPython(source, {globals: ns});
            ns.set("code", window.editor.getValue());
              box.value = "";
            it = iter([line])
            input = lambda prompt="": next(it)
            try:
              console()
            except StopIteration:
              pass
            `, {globals: ns});

        });
      }
main();
