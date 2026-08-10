import { Node } from "@tiptap/core";
import { NodeViewWrapper, ReactNodeViewRenderer } from "@tiptap/react";
import { File as FileIcon, Lock } from "lucide-react";

const REASONS = {
  detection: "Evidência do Blue Team — somente leitura",
  truncated: "Arquivo muito grande para edição no documento",
  unsupported: "Tipo de arquivo não editável no documento",
};

/**
 * Anything the editor cannot represent — uploaded files, blue-team evidences,
 * text too large to inline. It is shown in place, keeps its position in the
 * order, and is written back untouched.
 */
function EvidenceOpaqueView({ node, selected }) {
  const { name, fileName, reason } = node.attrs;

  return (
    <NodeViewWrapper
      className={`evidence-block my-4 ${selected ? "is-selected" : ""}`}
      data-evidence-type="opaque"
    >
      <div
        contentEditable={false}
        className="flex items-center gap-3 rounded-md border border-dashed border-border bg-muted/30 px-3 py-2"
      >
        <FileIcon className="h-4 w-4 shrink-0 text-muted-foreground" />
        <div className="min-w-0 flex-1">
          <div className="truncate text-sm text-foreground">{name || fileName}</div>
          <div className="text-xs text-muted-foreground">
            {REASONS[reason] || REASONS.unsupported}
          </div>
        </div>
        <Lock className="h-3.5 w-3.5 shrink-0 text-muted-foreground" />
      </div>
    </NodeViewWrapper>
  );
}

export const EvidenceOpaque = Node.create({
  name: "evidenceOpaque",
  group: "block",
  atom: true,
  selectable: true,
  draggable: true,

  addAttributes() {
    return {
      evidenceId: { default: null },
      name: { default: "" },
      fileName: { default: "" },
      fileType: { default: "other" },
      reason: { default: "unsupported" },
    };
  },

  parseHTML() {
    return [{ tag: 'div[data-evidence-type="opaque"]' }];
  },

  renderHTML() {
    return ["div", { "data-evidence-type": "opaque" }];
  },

  addNodeView() {
    return ReactNodeViewRenderer(EvidenceOpaqueView);
  },
});

export default EvidenceOpaque;
