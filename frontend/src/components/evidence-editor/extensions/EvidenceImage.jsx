import { Node } from "@tiptap/core";
import { NodeViewWrapper, ReactNodeViewRenderer } from "@tiptap/react";
import { ImageOff, Maximize2 } from "lucide-react";

import { useI18n } from "i18n";
import BlockTitleInput from "../BlockTitleInput";

/**
 * An image evidence. Atomic: the caption is the evidence `name`, edited in a
 * plain input, and the file itself is never touched by the editor.
 */
function EvidenceImageView({ node, updateAttributes, selected, editor, extension }) {
  const { t } = useI18n();
  const { src, name, fileName } = node.attrs;
  const readOnly = !editor.isEditable;

  return (
    <NodeViewWrapper
      className={`evidence-block my-4 ${selected ? "is-selected" : ""}`}
      data-evidence-type="image"
    >
      <figure className="m-0">
        {src ? (
          <div className="group relative">
            <img
              src={src}
              alt={name || fileName}
              loading="lazy"
              className="mx-auto block max-h-[420px] rounded-md border-b border-border"
            />
            <button
              type="button"
              title={t("evidence.enlarge")}
              onClick={() => extension.options.onOpenImage?.({ src, name, fileName })}
              className="absolute right-2 top-2 hidden rounded-md bg-black/60 p-1.5 text-white group-hover:block"
            >
              <Maximize2 className="h-4 w-4" />
            </button>
          </div>
        ) : (
          <div className="flex h-32 items-center justify-center gap-2 rounded-md border border-dashed border-border text-xs text-muted-foreground">
            <ImageOff className="h-4 w-4" /> {t("evidence.imageUnavailable")}
          </div>
        )}
        <figcaption contentEditable={false} className="mt-1">
          <BlockTitleInput
            value={name}
            readOnly={readOnly}
            onCommit={(next) => updateAttributes({ name: next })}
            placeholder={t("evidence.describeImage")}
            className="w-full bg-transparent text-center text-xs italic text-muted-foreground outline-none placeholder:not-italic placeholder:text-muted-foreground/60"
          />
        </figcaption>
      </figure>
    </NodeViewWrapper>
  );
}

export const EvidenceImage = Node.create({
  name: "evidenceImage",
  group: "block",
  atom: true,
  draggable: true,
  selectable: true,

  addOptions() {
    return { onOpenImage: null };
  },

  addAttributes() {
    return {
      evidenceId: { default: null },
      src: { default: null },
      name: { default: "" },
      fileName: { default: "" },
    };
  },

  parseHTML() {
    return [{ tag: 'figure[data-evidence-type="image"]' }];
  },

  renderHTML() {
    return ["figure", { "data-evidence-type": "image" }];
  },

  addNodeView() {
    return ReactNodeViewRenderer(EvidenceImageView);
  },
});

export default EvidenceImage;
