import { Node } from "@tiptap/core";
import {
  NodeViewContent,
  NodeViewWrapper,
  ReactNodeViewRenderer,
} from "@tiptap/react";

import BlockTitleInput from "../BlockTitleInput";

const PLACEHOLDERS = {
  source_code: "Código fonte",
  text: "Saída do comando",
};

/**
 * Source code and text-file evidences. The report prints these verbatim inside
 * a <pre> with no Markdown processing, so the node holds plain text with no
 * marks and no inline parsing.
 */
function EvidenceRawView({ node, updateAttributes, selected, editor }) {
  const fileType = node.attrs.fileType || "source_code";

  return (
    <NodeViewWrapper
      className={`evidence-block evidence-raw my-4 ${selected ? "is-selected" : ""}`}
      data-evidence-type={fileType}
    >
      <div className="overflow-hidden rounded-md border border-border bg-muted/40">
        <div contentEditable={false} className="border-b border-border px-3 py-1.5">
          <BlockTitleInput
            value={node.attrs.name}
            readOnly={!editor.isEditable}
            onCommit={(next) => updateAttributes({ name: next })}
            placeholder={PLACEHOLDERS[fileType] || PLACEHOLDERS.source_code}
            className="w-full bg-transparent text-xs font-semibold uppercase tracking-wide text-muted-foreground outline-none"
          />
        </div>
        <NodeViewContent
          as="pre"
          className="overflow-x-auto whitespace-pre px-3 py-2 font-mono text-xs text-foreground"
        />
      </div>
    </NodeViewWrapper>
  );
}

export const EvidenceRaw = Node.create({
  name: "evidenceRaw",
  group: "block",
  content: "text*",
  marks: "",
  code: true,
  defining: true,
  draggable: true,

  addAttributes() {
    return {
      evidenceId: { default: null },
      name: { default: "" },
      fileType: { default: "source_code" },
    };
  },

  parseHTML() {
    return [{ tag: "pre[data-evidence-raw]", preserveWhitespace: "full" }];
  },

  renderHTML() {
    return ["pre", { "data-evidence-raw": "" }, ["code", 0]];
  },

  addKeyboardShortcuts() {
    return {
      // The node holds verbatim text, so Enter has to insert a newline instead
      // of splitting the block the way it would in a paragraph.
      Enter: ({ editor }) => {
        if (!editor.isActive(this.name)) return false;
        return editor.commands.insertContent("\n");
      },
    };
  },

  addNodeView() {
    return ReactNodeViewRenderer(EvidenceRawView);
  },
});

export default EvidenceRaw;
