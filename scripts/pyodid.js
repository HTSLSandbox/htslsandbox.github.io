
async function main(){
        const source = await (await fetch("HTSL.py")).text();
        let pyodide = await loadPyodide();
        await pyodide.loadPackage("micropip");
        await pyodide.pyimport("micropip").install("lark");
        const output = document.getElementById("output");
        pyodide.setStdout({batched: line => output.textContent += line + "\n"});

        document.getElementById("buildbutton").addEventListener("click", () => {
          output.textContent = "";
          const ns = pyodide.toPy({__name__: "sandbox"});
          pyodide.runPython(source, {globals: ns});
          ns.set("code", window.editor.getValue());
          pyodide.runPython('load(code); call_container("function", "main")', {globals: ns});
        });
      }
main();
