import { useEffect, useLayoutEffect, useRef, useState } from "react";
import { createPortal } from "react-dom";
import { ChevronRight } from "lucide-react";

/** Grace period before a submenu closes, so the pointer can travel to it. */
const SUBMENU_CLOSE_DELAY = 280;

/**
 * Floating menu used by the right-click menu, the "+" gutter button and the
 * selection menu. The project has no popover primitive, so this is the one
 * place that implements positioning, click-outside and Escape.
 *
 * items: [{ label, icon, onSelect, items?, danger?, disabled?, separator? }]
 */
export default function Menu({ x, y, items, onClose, anchor = "start" }) {
  const ref = useRef(null);
  const closeTimer = useRef(0);
  const [pos, setPos] = useState({ left: x, top: y });
  const [flipSub, setFlipSub] = useState(false);
  const [openSub, setOpenSub] = useState(null);

  useLayoutEffect(() => {
    const el = ref.current;
    if (!el) return;
    const rect = el.getBoundingClientRect();
    const margin = 8;
    let left = anchor === "center" ? x - rect.width / 2 : x;
    let top = y;
    if (left + rect.width > window.innerWidth - margin) {
      left = window.innerWidth - rect.width - margin;
    }
    if (top + rect.height > window.innerHeight - margin) {
      top = Math.max(margin, y - rect.height);
    }
    left = Math.max(margin, left);
    setPos({ left, top: Math.max(margin, top) });
    // No room on the right for a submenu: open it to the left instead.
    setFlipSub(left + rect.width + 190 > window.innerWidth - margin);
  }, [x, y, anchor, items]);

  useEffect(() => {
    const onDown = (e) => {
      if (!ref.current?.contains(e.target)) onClose();
    };
    const onKey = (e) => {
      if (e.key === "Escape") {
        e.stopPropagation();
        onClose();
      }
    };
    document.addEventListener("mousedown", onDown, true);
    document.addEventListener("keydown", onKey, true);
    return () => {
      document.removeEventListener("mousedown", onDown, true);
      document.removeEventListener("keydown", onKey, true);
    };
  }, [onClose]);

  useEffect(() => () => clearTimeout(closeTimer.current), []);

  const holdSubmenu = (key) => {
    clearTimeout(closeTimer.current);
    if (key !== undefined) setOpenSub(key);
  };

  // Closing on a delay is what makes the submenu reachable: moving the pointer
  // towards it crosses sibling items, and closing on their mouseenter would
  // snatch it away mid-travel.
  const releaseSubmenu = () => {
    clearTimeout(closeTimer.current);
    closeTimer.current = setTimeout(() => setOpenSub(null), SUBMENU_CLOSE_DELAY);
  };

  // Depth of the list that owns the open submenu. Items deeper than it are
  // *inside* the submenu, so hovering them must keep it open, not close it.
  const openSubLevel = openSub === null ? null : Number(openSub.split("-")[0]);

  const renderItems = (list, level = 0) =>
    list.map((item, idx) => {
      if (item.separator) {
        return <div key={`sep-${idx}`} className="my-1 h-px bg-border" />;
      }

      const Icon = item.icon;
      const hasSub = Array.isArray(item.items) && item.items.length > 0;
      const key = `${level}-${idx}`;
      const isOpen = hasSub && openSub === key;

      return (
        <div
          key={key}
          className="relative"
          onMouseEnter={() => {
            if (hasSub) holdSubmenu(key);
            else if (openSubLevel !== null && level <= openSubLevel) releaseSubmenu();
            else holdSubmenu();
          }}
        >
          <button
            type="button"
            disabled={item.disabled}
            onClick={() => {
              if (item.disabled) return;
              if (hasSub) {
                holdSubmenu(key);
                return;
              }
              item.onSelect?.();
              onClose();
            }}
            className={`flex w-full items-center gap-2 rounded px-2 py-1.5 text-left text-xs transition-colors disabled:opacity-40 ${
              item.danger
                ? "text-destructive hover:bg-destructive/10"
                : "text-foreground hover:bg-muted"
            } ${isOpen ? "bg-muted" : ""}`}
          >
            {Icon ? <Icon className="h-3.5 w-3.5 shrink-0" /> : <span className="w-3.5" />}
            <span className="flex-1 truncate">{item.label}</span>
            {hasSub && <ChevronRight className="h-3.5 w-3.5 shrink-0 opacity-60" />}
          </button>

          {isOpen && (
            // The padding is on this wrapper, not the panel, so there is no
            // dead gap between the item and the submenu to fall through.
            <div
              className={`absolute top-0 z-10 ${
                flipSub ? "right-full pr-1" : "left-full pl-1"
              }`}
              onMouseEnter={() => holdSubmenu()}
            >
              <div className="max-h-[60vh] min-w-[176px] overflow-y-auto rounded-lg border border-border bg-popover p-1 shadow-xl">
                {renderItems(item.items, level + 1)}
              </div>
            </div>
          )}
        </div>
      );
    });

  return createPortal(
    <div
      ref={ref}
      style={{ left: pos.left, top: pos.top }}
      className="fixed z-[70] min-w-[184px] rounded-lg border border-border bg-popover p-1 shadow-xl animate-fade-in"
      onContextMenu={(e) => e.preventDefault()}
      onMouseLeave={releaseSubmenu}
    >
      {renderItems(items)}
    </div>,
    document.body
  );
}
