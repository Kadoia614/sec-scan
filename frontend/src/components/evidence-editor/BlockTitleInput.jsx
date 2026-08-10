import { useEffect, useRef, useState } from "react";

/**
 * Caption/title field of an evidence block.
 *
 * These inputs live inside ProseMirror node views, which is hostile ground: the
 * editor listens for mousedown on its root and turns a click inside an atomic
 * node into a node selection, and it re-syncs the DOM selection on every
 * transaction. Both push the caret to the end of the field while you type.
 *
 * So the field keeps its own draft, stops the events ProseMirror would hijack,
 * and only writes back to the node attribute on blur.
 */
export default function BlockTitleInput({
  value,
  onCommit,
  readOnly,
  placeholder,
  className,
}) {
  const [draft, setDraft] = useState(value || "");
  const focused = useRef(false);

  // Follow external changes (load, save, undo) but never while being typed in.
  useEffect(() => {
    if (!focused.current) setDraft(value || "");
  }, [value]);

  const commit = () => {
    focused.current = false;
    if (draft !== (value || "")) onCommit(draft);
  };

  return (
    <input
      value={draft}
      readOnly={readOnly}
      placeholder={placeholder}
      className={className}
      onMouseDown={(e) => e.stopPropagation()}
      onClick={(e) => e.stopPropagation()}
      onFocus={() => {
        focused.current = true;
      }}
      onChange={(e) => setDraft(e.target.value)}
      onBlur={commit}
      onKeyDown={(e) => {
        // Let the document-level save shortcut through.
        if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "s") return;
        e.stopPropagation();
        if (e.key === "Enter" || e.key === "Escape") {
          e.preventDefault();
          e.currentTarget.blur();
        }
      }}
    />
  );
}
