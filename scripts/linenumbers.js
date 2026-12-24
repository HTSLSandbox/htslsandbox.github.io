import grammar from "../htsl.tmLanguage.json" with { type: "json" };
const editor = CodeMirror.fromTextArea(document.getElementById("code"), {
  lineNumbers: true,
  autofocus: true
});
import grammar from "./htsl.tmLanguage.json" with { type: "json" };
import { createHighlighter } from "https://esm.sh/shiki@3";

const editor = CodeMirror.fromTextArea(document.getElementById("code"), {
  lineNumbers: true,
  autofocus: true
});

const shiki = await createHighlighter({
  themes: ["github-light"],
  langs: [{ ...grammar, name: "htsl" }]
});

function paint() {
  const lines = shiki.codeToTokensBase(editor.getValue(), {
    lang: "htsl",
    theme: "github-light"
  });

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

  editor.refresh();
}

editor.on("change", paint);
paint();
