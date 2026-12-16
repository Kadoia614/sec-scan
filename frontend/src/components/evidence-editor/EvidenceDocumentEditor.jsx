import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { EditorContent, useEditor } from "@tiptap/react";
import { BubbleMenu } from "@tiptap/react/menus";
import StarterKit from "@tiptap/starter-kit";
import { Placeholder } from "@tiptap/extensions";
import { NodeSelection } from "@tiptap/pm/state";
import {
  Check,
  CloudOff,
  Code,
  Copy,
  GripVertical,
  Heading1,
  Heading2,
  Image as ImageIcon,
  List,
  ListOrdered,
  Loader2,
  MoreHorizontal,
  Pilcrow,
  Plus,
  StickyNote,
  Trash2,
} from "lucide-react";

import { useI18n } from "i18n";
import ImageViewerModal from "../ImageViewerModal";
import FloatingToolbar from "./FloatingToolbar";
import Menu from "./Menu";
import { EvidenceBlockId } from "./extensions/EvidenceBlockId";
import { EvidenceImage } from "./extensions/EvidenceImage";
import { EvidenceNote } from "./extensions/EvidenceNote";
import { EvidenceOpaque } from "./extensions/EvidenceOpaque";
import { EvidenceRaw } from "./extensions/EvidenceRaw";
import { QuotedLine } from "./extensions/QuotedLine";
import { buildDocument, baselineMarkdown, extractBlocks } from "./documentModel";
import {
  NEW_BLOCKS,
  blockAt,
  convertBlock,
  deleteBlock,
  duplicateBlock,
  insertBlock,
} from "./blockActions";
import { useBlockGutter } from "./useBlockGutter";
import "./editorStyles.css";

/**
 * Autosave pacing. The document is saved when you stop typing, not while you
 * type: a pause of AUTOSAVE_IDLE triggers it, leaving the editor also flushes,
 * and AUTOSAVE_MAX_WAIT caps how long a continuous typing session can go
 * without anything reaching the server.
 */
const AUTOSAVE_IDLE = 4000;
const AUTOSAVE_MAX_WAIT = 30000;
/** How often the document snapshot is refreshed, for the flush on unmount. */
const SNAPSHOT_THROTTLE = 2000;

/** Position of the top-level block a selection sits in. */
function blockPosOf(selection) {
  if (selection instanceof NodeSelection) return selection.from;
  const $from = selection.$from;
  return $from.depth > 0 ? $from.before(1) : $from.pos;
}

const TYPE_ITEMS = [
  { labelKey: "editor.block.text", icon: Pilcrow, target: "paragraph" },
  { labelKey: "editor.block.heading1", icon: Heading1, target: "heading1" },
  { labelKey: "editor.block.heading2", icon: Heading2, target: "heading2" },
  { labelKey: "editor.block.bulletList", icon: List, target: "bulletList" },
  { labelKey: "editor.block.orderedList", icon: ListOrdered, target: "orderedList" },
  { labelKey: "editor.block.note", icon: StickyNote, target: "note" },
  { labelKey: "editor.block.code", icon: Code, target: "source_code" },
];

export default function EvidenceDocumentEditor({
  adapter,
  readOnly = false,
  onDirtyChange,
  onSaved,
}) {
  const { t, tf } = useI18n();
  const containerRef = useRef(null);
  const editorRef = useRef(null);
  const fileInputRef = useRef(null);
  const insertPosRef = useRef(null);
  const sourcesRef = useRef(new Map());
  const baselineRef = useRef(new Map());
  const objectUrlsRef = useRef([]);
  const readyRef = useRef(false);
  const savingRef = useRef(false);
  const pendingRef = useRef(false);
  const rehydratingRef = useRef(false);
  const revisionRef = useRef(0);
  const dirtyRef = useRef(false);
  const saveTimerRef = useRef(0);
  const firstDirtyAtRef = useRef(0);
  const snapshotAtRef = useRef(0);
  // Latest document, kept outside the editor so the flush on unmount still has
  // it after Tiptap has destroyed the instance.
  const docRef = useRef(null);
  const scheduleSaveRef = useRef(null);
  const flushSaveRef = useRef(null);

  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [dirty, setDirty] = useState(false);
  const [savedAt, setSavedAt] = useState(null);
  const [menu, setMenu] = useState(null); // { x, y, items }
  const [viewingImage, setViewingImage] = useState(null);

  dirtyRef.current = dirty;

  /** Refresh the snapshot used by the flush on unmount. Throttled: serialising
   *  the document on every keystroke is needless work. */
  const captureDoc = useCallback((force = false) => {
    const editorInstance = editorRef.current;
    if (!editorInstance || editorInstance.isDestroyed) return docRef.current;
    const now = Date.now();
    if (force || now - snapshotAtRef.current >= SNAPSHOT_THROTTLE) {
      snapshotAtRef.current = now;
      docRef.current = editorInstance.getJSON();
    }
    return docRef.current;
  }, []);

  /** Every edit marks the document dirty and schedules the autosave. */
  const markDirty = useCallback(() => {
    if (rehydratingRef.current) return; // our own id write-back
    revisionRef.current += 1;
    captureDoc();
    setDirty((prev) => {
      if (!prev) onDirtyChange?.(true);
      return true;
    });
    scheduleSaveRef.current?.();
  }, [captureDoc, onDirtyChange]);

  /** Position of the top-level block the caret (or node selection) is in. */
  const currentBlockPos = useCallback(() => {
    const editorInstance = editorRef.current;
    if (!editorInstance || editorInstance.isDestroyed) return null;
    return blockPosOf(editorInstance.state.selection);
  }, []);

  /**
   * Upload images and add them to the document as new blocks.
   *
   * Always inserted *next to* the reference block, never onto it: inserting at
   * the selection would overwrite whatever is selected — an image pasted while
   * another image was selected used to replace it.
   */
  const uploadAndInsert = useCallback(
    async (files, target) => {
      const list = Array.isArray(files) ? files : [files];
      let pos = target?.pos ?? null;
      let where = target?.where ?? "after";

      for (const file of list) {
        try {
          const evidence = await adapter.uploadImage(file);
          const url = URL.createObjectURL(file);
          objectUrlsRef.current.push(url);
          sourcesRef.current.set(evidence.id, {
            ...evidence,
            editable: true,
            content: null,
          });

          const node = {
            type: "evidenceImage",
            attrs: {
              evidenceId: evidence.id,
              src: url,
              name: evidence.name || "",
              fileName: evidence.file_name,
            },
          };

          const editorInstance = editorRef.current;
          if (!editorInstance || editorInstance.isDestroyed) return;

          const anchor = pos ?? currentBlockPos();
          pos =
            anchor == null
              ? insertBlock(
                  editorInstance,
                  editorInstance.state.doc.content.size,
                  node,
                  "before"
                )
              : insertBlock(editorInstance, anchor, node, where);
          // Further images of the same paste line up after this one.
          where = "after";
          markDirty();
        } catch (err) {
          setError(err.response?.data?.detail || t("editor.errorUploadImage"));
        }
      }
    },
    [adapter, currentBlockPos, markDirty, t]
  );

  const extensions = useMemo(
    () => [
      StarterKit.configure({
        heading: { levels: [1, 2] },
        // Everything the Markdown dialect cannot round-trip is off, so pasted
        // content is normalised on the way in instead of being lost on save.
        blockquote: false,
        horizontalRule: false,
        strike: false,
      }),
      Placeholder.configure({
        placeholder: t("editor.placeholder"),
      }),
      EvidenceBlockId,
      EvidenceImage.configure({ onOpenImage: setViewingImage }),
      EvidenceNote,
      EvidenceRaw,
      EvidenceOpaque,
      QuotedLine,
    ],
    [t]
  );

  const editor = useEditor(
    {
      extensions,
      editable: !readOnly,
      content: { type: "doc", content: [{ type: "paragraph" }] },
      onUpdate: markDirty,
      onBlur: () => flushSaveRef.current?.(),
      editorProps: {
        attributes: { class: "min-h-[50vh] focus:outline-none" },
        handlePaste: (view, event) => {
          const images = Array.from(event.clipboardData?.files || []).filter(
            (f) => f.type.startsWith("image/")
          );
          if (images.length === 0) return false;
          event.preventDefault();

          const named = images.map((image, i) => {
            const ext = image.type.split("/")[1] || "png";
            return new File(
              [image],
              image.name || `clipboard_${Date.now()}_${i}.${ext}`,
              { type: image.type }
            );
          });
          uploadAndInsert(named, {
            pos: blockPosOf(view.state.selection),
            where: "after",
          });
          return true;
        },
        handleDrop: (view, event) => {
          const images = Array.from(event.dataTransfer?.files || []).filter(
            (f) => f.type.startsWith("image/")
          );
          if (images.length === 0) return false;
          event.preventDefault();

          // Land where it was dropped, not where the caret happens to be.
          const found = view.posAtCoords({
            left: event.clientX,
            top: event.clientY,
          });
          let pos = null;
          if (found) {
            const $pos = view.state.doc.resolve(
              found.inside >= 0 ? found.inside : found.pos
            );
            pos = $pos.depth > 0 ? $pos.before(1) : $pos.pos;
          }
          uploadAndInsert(images, { pos, where: "after" });
          return true;
        },
      },
    },
    [extensions, readOnly]
  );

  editorRef.current = editor;

  /* ------------------------------------------------------------- loading -- */

  const load = useCallback(async () => {
    if (!editor) return;
    readyRef.current = false;
    setLoading(true);
    setError("");
    try {
      const data = await adapter.loadDocument();
      const { doc, sources } = buildDocument(data.blocks);
      sourcesRef.current = sources;
      baselineRef.current = baselineMarkdown(doc, sources);
      editor.commands.setContent(doc, { emitUpdate: false });
      docRef.current = editor.getJSON();
      setDirty(false);
      onDirtyChange?.(false);
      readyRef.current = true;
    } catch (err) {
      setError(err.response?.data?.detail || t("editor.errorLoad"));
    } finally {
      setLoading(false);
    }
  }, [adapter, editor, onDirtyChange, t]);

  useEffect(() => {
    load();
  }, [load]);

  useEffect(
    () => () => {
      objectUrlsRef.current.forEach((url) => URL.revokeObjectURL(url));
    },
    []
  );

  /* ------------------------------------------------------------- autosave -- */

  /**
   * Write the ids of freshly created evidences back onto the document.
   *
   * Reloading the document after each save would be simpler, but with autosave
   * that happens while the user is typing and would throw the caret away. So
   * only the `evidenceId` attributes are patched, in a transaction that changes
   * no content and is kept out of the undo history.
   */
  const applyNewIds = useCallback((blocks, anchors, blockIds, snapshot) => {
    const editorInstance = editorRef.current;
    // Gone already (the user navigated away mid-save): the ids land on the
    // next load, and nothing is lost.
    if (!editorInstance || editorInstance.isDestroyed || !blockIds) return;

    const current = editorInstance.getJSON();
    const before = snapshot.content || [];
    const after = current.content || [];
    const sameShape =
      before.length === after.length &&
      after.every((node, i) => node.type === before[i].type);
    // The document moved while the request was in flight; the next save
    // reconciles it.
    if (!sameShape) return;

    const offsets = [];
    editorInstance.state.doc.forEach((_, offset) => offsets.push(offset));

    let tr = editorInstance.state.tr;
    let changed = false;

    blocks.forEach((block, i) => {
      if (block.id !== null) return;
      const newId = blockIds[i];
      if (!newId) return;
      for (const index of anchors[i] || []) {
        const offset = offsets[index];
        const node = editorInstance.state.doc.maybeChild(index);
        if (offset == null || !node) continue;
        tr = tr.setNodeMarkup(offset, undefined, {
          ...node.attrs,
          evidenceId: newId,
        });
        changed = true;
      }
    });

    if (!changed) return;
    tr.setMeta("addToHistory", false);
    rehydratingRef.current = true;
    editorInstance.view.dispatch(tr);
    rehydratingRef.current = false;
    docRef.current = editorInstance.getJSON();
  }, []);

  const saveNow = useCallback(async () => {
    if (!readyRef.current || readOnly) return;
    if (savingRef.current) {
      pendingRef.current = true;
      return;
    }

    const snapshot = captureDoc(true);
    if (!snapshot) return;

    firstDirtyAtRef.current = 0;

    const { blocks, anchors, knownIds } = extractBlocks(
      snapshot,
      sourcesRef.current,
      baselineRef.current
    );
    const revision = revisionRef.current;

    savingRef.current = true;
    setSaving(true);
    setError("");
    try {
      const data = await adapter.saveDocument({ blocks, knownIds });

      sourcesRef.current = new Map((data.blocks || []).map((b) => [b.id, b]));
      applyNewIds(blocks, anchors, data.block_ids, snapshot);
      baselineRef.current = baselineMarkdown(
        docRef.current || snapshot,
        sourcesRef.current
      );

      // Only clear the flag if nothing was typed while the request was away.
      if (revisionRef.current === revision) {
        setDirty(false);
        onDirtyChange?.(false);
      }
      setSavedAt(Date.now());
      setNotice(
        data.conflicts?.length
          ? tf("editor.conflictNotice", { n: data.conflicts.length })
          : ""
      );
      onSaved?.(data);
    } catch (err) {
      setError(err.response?.data?.detail || t("editor.errorSave"));
    } finally {
      savingRef.current = false;
      setSaving(false);
      if (pendingRef.current) {
        pendingRef.current = false;
        scheduleSaveRef.current?.();
      }
    }
  }, [adapter, applyNewIds, captureDoc, onDirtyChange, onSaved, readOnly, t, tf]);

  const saveRef = useRef(saveNow);
  saveRef.current = saveNow;

  /** Wait for a typing pause, but never longer than AUTOSAVE_MAX_WAIT since the
   *  first unsaved change. */
  const scheduleSave = useCallback(() => {
    const now = Date.now();
    if (!firstDirtyAtRef.current) firstDirtyAtRef.current = now;
    const waited = now - firstDirtyAtRef.current;
    const delay = Math.max(0, Math.min(AUTOSAVE_IDLE, AUTOSAVE_MAX_WAIT - waited));

    clearTimeout(saveTimerRef.current);
    saveTimerRef.current = setTimeout(() => saveRef.current(), delay);
  }, []);

  /** Leaving the editor is a natural moment to persist. */
  const flushSave = useCallback(() => {
    if (!dirtyRef.current) return;
    clearTimeout(saveTimerRef.current);
    saveRef.current();
  }, []);
  scheduleSaveRef.current = scheduleSave;
  flushSaveRef.current = flushSave;

  // Flush anything still pending when leaving the editor.
  useEffect(
    () => () => {
      clearTimeout(saveTimerRef.current);
      if (dirtyRef.current) saveRef.current();
    },
    []
  );

  useEffect(() => {
    const onKey = (e) => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "s") {
        e.preventDefault();
        clearTimeout(saveTimerRef.current);
        saveRef.current();
      }
    };
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, []);

  /* --------------------------------------------------------------- menus -- */

  const { hovered, blockPosAt, startBlockDrag, endBlockDrag } = useBlockGutter(
    editor,
    containerRef
  );

  const pickImage = useCallback((pos, where) => {
    insertPosRef.current = { pos, where };
    fileInputRef.current?.click();
  }, []);

  const insertItems = useCallback(
    (pos, where = "after") => {
      const add = (build) => () => insertBlock(editor, pos, build(), where);
      return [
        { label: t("editor.block.text"), icon: Pilcrow, onSelect: add(NEW_BLOCKS.paragraph) },
        { label: t("editor.block.heading1"), icon: Heading1, onSelect: add(NEW_BLOCKS.heading1) },
        { label: t("editor.block.heading2"), icon: Heading2, onSelect: add(NEW_BLOCKS.heading2) },
        { label: t("editor.block.bulletList"), icon: List, onSelect: add(NEW_BLOCKS.bulletList) },
        {
          label: t("editor.block.orderedList"),
          icon: ListOrdered,
          onSelect: add(NEW_BLOCKS.orderedList),
        },
        { separator: true },
        { label: t("editor.block.note"), icon: StickyNote, onSelect: add(NEW_BLOCKS.note) },
        { label: t("editor.block.code"), icon: Code, onSelect: add(NEW_BLOCKS.source_code) },
        {
          label: t("editor.block.image"),
          icon: ImageIcon,
          onSelect: () => pickImage(pos, where),
        },
      ];
    },
    [editor, pickImage, t]
  );

  const blockItems = useCallback(
    (pos) => {
      const node = blockAt(editor, pos);
      const isImage = node?.type.name === "evidenceImage";
      const isOpaque = node?.type.name === "evidenceOpaque";

      return [
        {
          label: t("editor.changeType"),
          icon: Pilcrow,
          disabled: isImage || isOpaque,
          items: TYPE_ITEMS.map((item) => ({
            label: t(item.labelKey),
            icon: item.icon,
            onSelect: () => convertBlock(editor, pos, item.target),
          })),
        },
        { label: t("editor.insertAbove"), icon: Plus, items: insertItems(pos, "before") },
        { label: t("editor.insertBelow"), icon: Plus, items: insertItems(pos, "after") },
        { separator: true },
        {
          label: t("editor.duplicate"),
          icon: Copy,
          disabled: isImage || isOpaque,
          onSelect: () => duplicateBlock(editor, pos),
        },
        {
          label: t("common.delete"),
          icon: Trash2,
          danger: true,
          disabled: isOpaque,
          onSelect: () => deleteBlock(editor, pos),
        },
      ];
    },
    [editor, insertItems, t]
  );

  const openBlockMenu = useCallback(
    (x, y, pos) => setMenu({ x, y, items: blockItems(pos) }),
    [blockItems]
  );

  const onContextMenu = useCallback(
    (e) => {
      if (readOnly || !editor) return;
      const pos = blockPosAt(e.clientX, e.clientY);
      if (pos == null) return;
      e.preventDefault();
      editor.view.dispatch(
        editor.state.tr.setSelection(
          NodeSelection.create(editor.state.doc, pos)
        )
      );
      openBlockMenu(e.clientX, e.clientY, pos);
    },
    [blockPosAt, editor, openBlockMenu, readOnly]
  );

  const selectedBlockPos = () => {
    const selection = editor?.state.selection;
    if (selection instanceof NodeSelection) return selection.from;
    const $from = selection?.$from;
    return $from && $from.depth > 0 ? $from.before(1) : null;
  };

  /* ---------------------------------------------------------------- view -- */

  return (
    <div className="evidence-doc relative">
      <FloatingToolbar editor={editor} />

      <div className="flex items-center justify-between gap-3 px-2 pb-2">
        <div className="min-h-[20px] text-xs">
          {notice && <span className="text-amber-500">{notice}</span>}
        </div>

        <div className="flex items-center gap-2 text-xs">
          {error ? (
            <>
              <span className="flex items-center gap-1.5 text-destructive">
                <CloudOff className="h-3.5 w-3.5" /> {error}
              </span>
              <button
                type="button"
                onClick={() => {
                  clearTimeout(saveTimerRef.current);
                  saveRef.current();
                }}
                className="h-7 rounded border border-input px-2 hover:bg-muted"
              >
                {t("editor.retry")}
              </button>
            </>
          ) : saving ? (
            <span className="flex items-center gap-1.5 text-muted-foreground">
              <Loader2 className="h-3.5 w-3.5 animate-spin" /> {t("common.saving")}
            </span>
          ) : dirty ? (
            <span className="text-muted-foreground">{t("editor.pendingChanges")}</span>
          ) : savedAt ? (
            <span className="flex items-center gap-1.5 text-muted-foreground">
              <Check className="h-3.5 w-3.5" /> {t("editor.autosaved")}
            </span>
          ) : null}
        </div>
      </div>

      <div
        ref={containerRef}
        onContextMenu={onContextMenu}
        className="relative w-full rounded-2xl border border-border bg-card px-14 py-10 shadow-sm sm:px-16"
      >
        {loading && (
          <div className="absolute inset-0 z-10 flex items-center justify-center rounded-2xl bg-card/70">
            <Loader2 className="h-5 w-5 animate-spin text-muted-foreground" />
          </div>
        )}

        {!readOnly && hovered && (
          <div
            className="absolute left-1.5 z-10 flex items-center gap-0.5 sm:left-3"
            style={{ top: hovered.top }}
          >
            <button
              type="button"
              title={t("editor.insertElement")}
              onClick={(e) =>
                setMenu({
                  x: e.clientX,
                  y: e.clientY,
                  items: insertItems(hovered.pos),
                })
              }
              className="flex h-6 w-6 items-center justify-center rounded-full border border-border bg-card text-muted-foreground transition-colors hover:border-primary hover:text-primary"
            >
              <Plus className="h-3.5 w-3.5" />
            </button>
            <button
              type="button"
              title={t("editor.dragToMove")}
              draggable
              onDragStart={(e) => startBlockDrag(e, hovered.pos)}
              onDragEnd={endBlockDrag}
              onClick={(e) => openBlockMenu(e.clientX, e.clientY, hovered.pos)}
              className="flex h-6 w-4 cursor-grab items-center justify-center rounded text-muted-foreground hover:bg-muted active:cursor-grabbing"
            >
              <GripVertical className="h-3.5 w-3.5" />
            </button>
          </div>
        )}

        <EditorContent editor={editor} />

        {editor && !editor.isDestroyed && !readOnly && (
          <BubbleMenu
            editor={editor}
            shouldShow={({ state }) => state.selection instanceof NodeSelection}
            options={{ placement: "top" }}
          >
            <div className="flex items-center gap-0.5 rounded-lg border border-border bg-popover p-1 shadow-xl">
              <button
                type="button"
                title={t("editor.moreActions")}
                onClick={(e) => {
                  const pos = selectedBlockPos();
                  if (pos != null) openBlockMenu(e.clientX, e.clientY, pos);
                }}
                className="flex h-7 items-center gap-1 rounded px-2 text-xs text-foreground hover:bg-muted"
              >
                <MoreHorizontal className="h-3.5 w-3.5" /> {t("editor.actions")}
              </button>
              <button
                type="button"
                title={t("editor.duplicate")}
                onClick={() => {
                  const pos = selectedBlockPos();
                  if (pos != null) duplicateBlock(editor, pos);
                }}
                className="flex h-7 w-7 items-center justify-center rounded text-muted-foreground hover:bg-muted hover:text-foreground"
              >
                <Copy className="h-3.5 w-3.5" />
              </button>
              <button
                type="button"
                title={t("common.delete")}
                onClick={() => {
                  const pos = selectedBlockPos();
                  if (pos != null) deleteBlock(editor, pos);
                }}
                className="flex h-7 w-7 items-center justify-center rounded text-destructive hover:bg-destructive/10"
              >
                <Trash2 className="h-3.5 w-3.5" />
              </button>
            </div>
          </BubbleMenu>
        )}
      </div>

      {menu && (
        <Menu
          x={menu.x}
          y={menu.y}
          items={menu.items}
          onClose={() => setMenu(null)}
        />
      )}

      <input
        ref={fileInputRef}
        type="file"
        accept="image/*"
        multiple
        className="hidden"
        onChange={(e) => {
          const files = Array.from(e.target.files || []);
          if (files.length) uploadAndInsert(files, insertPosRef.current);
          insertPosRef.current = null;
          e.target.value = "";
        }}
      />

      {viewingImage && (
        <ImageViewerModal
          src={viewingImage.src}
          alt={viewingImage.name}
          fileName={viewingImage.fileName}
          onClose={() => setViewingImage(null)}
        />
      )}
    </div>
  );
}
