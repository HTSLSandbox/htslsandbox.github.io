const editor = CodeMirror.fromTextArea(document.getElementById("code"), {
  lineNumbers: true,
  autofocus: true
});

try {
  const { createHighlighter } = await import("https://esm.sh/shiki@3");

  const response = await fetch(new URL("https://htslsandbox.github.io/htsl.json", import.meta.url));
  const grammar = await response.json();

  const shiki = await createHighlighter({
    themes: ["github-dark"],
    langs: [{ ...grammar, name: "htsl" }]
  });

  function paint() {
    const lines = shiki.codeToTokensBase(editor.getValue(), { lang: "htsl", theme: "github-dark" });
    editor.operation(() => {
      editor.getAllMarks().forEach(mark => mark.clear());
      lines.forEach((tokens, line) => {
        let ch = 0;
        for (const token of tokens) {
          const end = ch + token.content.length;
          editor.markText({ line, ch }, { line, ch: end }, { css: `color: ${token.color}` });
          ch = end;
        }
      });
    });
  }

  editor.on("change", paint);
  paint();
} catch (error) {
  console.error(error);
  alert("Highlighting failed: " + error.message);
}

document.getElementById("buildbutton").addEventListener("click", async () => {
  const res = await fetch("http://127.0.0.1:5001/run", {
  method: "POST",
  headers: {"Content-Type": "application/json"},
  body: JSON.stringify({code: editor.getValue()})
  });
});
