const editor = CodeMirror.fromTextArea(document.getElementById("code"), {
  lineNumbers: true,
  autofocus: true
});
window.editor = editor;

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
