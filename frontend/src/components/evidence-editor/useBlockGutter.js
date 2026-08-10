import { useCallback, useEffect, useRef, useState } from "react";
import { NodeSelection } from "@tiptap/pm/state";

/**
 * Tracks which top-level block the pointer is over, so the gutter can show the
 * "+" and the drag handle next to it, and drives the block drag.
 */
export function useBlockGutter(editor, containerRef) {
  const [hovered, setHovered] = useState(null); // { pos, top, height }
  const frame = useRef(0);
  const dragging = useRef(false);

  const blockPosAt = useCallback(
    (clientX, clientY) => {
      if (!editor) return null;
      const view = editor.view;
      // Clamp the pointer into the text column before resolving. Otherwise the
      // gutter — which sits in the page margin, outside the content — resolves
      // to nothing and the "+" vanishes the moment you reach for it. Clamping
      // makes the whole row hoverable, not just the text itself.
      const content = view.dom.getBoundingClientRect();
      const left = Math.min(
        Math.max(clientX, content.left + 2),
        content.right - 2
      );
      const found = view.posAtCoords({ left, top: clientY });
      if (!found) return null;
      const $pos = view.state.doc.resolve(
        found.inside >= 0 ? found.inside : found.pos
      );
      if ($pos.depth === 0) {
        const node = view.state.doc.nodeAt($pos.pos);
        return node ? $pos.pos : null;
      }
      return $pos.before(1);
    },
    [editor]
  );

  useEffect(() => {
    const container = containerRef.current;
    if (!editor || !container) return undefined;

    const onMove = (e) => {
      // Never move the handle mid-drag: re-rendering it unmounts the element
      // the browser is dragging and the drag is cancelled.
      if (dragging.current) return;
      cancelAnimationFrame(frame.current);
      frame.current = requestAnimationFrame(() => {
        if (dragging.current) return;
        const pos = blockPosAt(e.clientX, e.clientY);
        if (pos == null) {
          setHovered(null);
          return;
        }
        const dom = editor.view.nodeDOM(pos);
        const el = dom?.nodeType === 1 ? dom : dom?.parentElement;
        if (!el) {
          setHovered(null);
          return;
        }
        const rect = el.getBoundingClientRect();
        const base = container.getBoundingClientRect();
        setHovered({ pos, top: rect.top - base.top, height: rect.height });
      });
    };

    const onLeave = () => {
      if (dragging.current) return;
      cancelAnimationFrame(frame.current);
      setHovered(null);
    };

    container.addEventListener("mousemove", onMove);
    container.addEventListener("mouseleave", onLeave);
    return () => {
      cancelAnimationFrame(frame.current);
      container.removeEventListener("mousemove", onMove);
      container.removeEventListener("mouseleave", onLeave);
    };
  }, [editor, containerRef, blockPosAt]);

  /**
   * Start dragging a whole block. The handle lives outside the editor DOM, so
   * ProseMirror's own dragstart never fires: we select the node and hand the
   * slice to `view.dragging` ourselves, which is what its drop handler reads.
   */
  const startBlockDrag = useCallback(
    (event, pos) => {
      if (!editor) return;
      const view = editor.view;
      const node = view.state.doc.nodeAt(pos);
      if (!node) return;

      dragging.current = true;

      const selection = NodeSelection.create(view.state.doc, pos);
      view.dispatch(view.state.tr.setSelection(selection));

      // Chrome refuses to start a drag with an empty payload, which is why the
      // handle looked dead.
      event.dataTransfer.clearData();
      event.dataTransfer.setData("text/plain", node.textContent || " ");
      event.dataTransfer.effectAllowed = "move";

      const dom = view.nodeDOM(pos);
      const el = dom?.nodeType === 1 ? dom : dom?.parentElement;
      if (el) event.dataTransfer.setDragImage(el, 12, 12);

      // Must come after setDragImage: ProseMirror reads this on drop.
      view.dragging = { slice: view.state.selection.content(), move: true };
    },
    [editor]
  );

  const endBlockDrag = useCallback(() => {
    dragging.current = false;
    if (editor) editor.view.dragging = null;
    setHovered(null);
  }, [editor]);

  return { hovered, setHovered, blockPosAt, startBlockDrag, endBlockDrag };
}

export default useBlockGutter;
