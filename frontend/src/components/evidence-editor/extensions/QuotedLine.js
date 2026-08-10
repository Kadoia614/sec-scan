import { Extension } from "@tiptap/core";
import { Plugin, PluginKey } from "@tiptap/pm/state";
import { Decoration, DecorationSet } from "@tiptap/pm/view";

import { QUOTED_LINE_RE } from "../../../lib/markdown";

/**
 * Shows a paragraph that is nothing but a quoted sentence as a citation, the
 * way the report and the console preview render it.
 *
 * This is a decoration, not a node: the paragraph stays an ordinary paragraph
 * in the document and in the stored Markdown, so nothing about the round-trip
 * changes — it only looks like what it will become.
 */
export const QuotedLine = Extension.create({
  name: "quotedLine",

  addProseMirrorPlugins() {
    return [
      new Plugin({
        key: new PluginKey("quotedLine"),
        props: {
          decorations(state) {
            const decorations = [];
            state.doc.descendants((node, pos) => {
              if (node.type.name !== "paragraph") return undefined;
              if (QUOTED_LINE_RE.test(node.textContent)) {
                decorations.push(
                  Decoration.node(pos, pos + node.nodeSize, {
                    class: "is-quoted-line",
                  })
                );
              }
              return false; // paragraphs hold inline content only
            });
            return DecorationSet.create(state.doc, decorations);
          },
        },
      }),
    ];
  },
});

export default QuotedLine;
