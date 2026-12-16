import { Node } from "@tiptap/core";
import {
  NodeViewContent,
  NodeViewWrapper,
  ReactNodeViewRenderer,
} from "@tiptap/react";

import { useI18n } from "i18n";
import BlockTitleInput from "../BlockTitleInput";

/**
 * A note evidence. Its body is rich text stored as Markdown, exactly like body
 * text, but the report wraps it in a highlighted box titled with the evidence
 * `name` — so the title lives in an input, not in the flow.
 */
function EvidenceNoteView({ node, updateAttributes, selected, editor }) {
  const { t } = useI18n();
  return (
    <NodeViewWrapper
      className={`evidence-block evidence-note my-4 ${selected ? "is-selected" : ""}`}
      data-evidence-type="note"
    >
      <div className="overflow-hidden rounded-md border border-amber-500/40 bg-amber-500/5">
        <div contentEditable={false} className="border-b border-amber-500/30 px-3 py-1.5">
          <BlockTitleInput
            value={node.attrs.name}
            readOnly={!editor.isEditable}
            onCommit={(next) => updateAttributes({ name: next })}
            placeholder={t("evidence.notePlaceholder")}
            className="w-full bg-transparent text-xs font-semibold uppercase tracking-wide text-amber-500 outline-none placeholder:text-amber-500/50"
          />
        </div>
        <NodeViewContent className="px-3 py-2 text-sm" />
      </div>
    </NodeViewWrapper>
  );
}

export const EvidenceNote = Node.create({
  name: "evidenceNote",
  group: "block",
  content: "block+",
  defining: true,
  draggable: true,

  addAttributes() {
    return {
      evidenceId: { default: null },
      name: { default: "" },
    };
  },

  parseHTML() {
    return [{ tag: 'div[data-evidence-type="note"]' }];
  },

  renderHTML() {
    return ["div", { "data-evidence-type": "note" }, 0];
  },

  addNodeView() {
    return ReactNodeViewRenderer(EvidenceNoteView);
  },
});

export default EvidenceNote;
