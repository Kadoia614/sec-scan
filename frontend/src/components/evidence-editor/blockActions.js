/**
 * Block-level operations shared by the right-click menu, the "+" gutter button
 * and the selection menu.
 */

const RICH_TEXT_NODES = new Set([
  "paragraph",
  "heading",
  "bulletList",
  "orderedList",
  "codeBlock",
]);

export const RICH_TARGETS = new Set([
  "paragraph",
  "heading1",
  "heading2",
  "bulletList",
  "orderedList",
]);

function textToParagraph(text) {
  const content = [];
  String(text || "")
    .split("\n")
    .forEach((line, idx) => {
      if (idx > 0) content.push({ type: "hardBreak" });
      if (line) content.push({ type: "text", text: line });
    });
  return { type: "paragraph", ...(content.length ? { content } : {}) };
}

/** The rich-text blocks that represent a node's content. */
function richContentOf(node) {
  const json = node.toJSON();
  if (json.type === "evidenceNote") {
    return json.content?.length ? json.content : [{ type: "paragraph" }];
  }
  if (json.type === "evidenceRaw") {
    return [textToParagraph((json.content || []).map((n) => n.text || "").join(""))];
  }
  if (RICH_TEXT_NODES.has(json.type)) return [json];
  return [{ type: "paragraph" }];
}

function stripIds(json) {
  if (Array.isArray(json)) return json.map(stripIds);
  if (!json || typeof json !== "object") return json;
  const next = { ...json };
  if (next.attrs) {
    next.attrs = { ...next.attrs, evidenceId: null };
  }
  if (next.content) next.content = stripIds(next.content);
  return next;
}

function applyRichTarget(editor, pos, target) {
  editor
    .chain()
    .setTextSelection(pos + 1)
    .command(({ commands }) => {
      switch (target) {
        case "heading1":
          return commands.setNode("heading", { level: 1 });
        case "heading2":
          return commands.setNode("heading", { level: 2 });
        case "bulletList":
          return commands.toggleBulletList();
        case "orderedList":
          return commands.toggleOrderedList();
        case "paragraph":
        default:
          return commands.setParagraph();
      }
    })
    .run();
}

export function blockAt(editor, pos) {
  return editor?.state.doc.nodeAt(pos) || null;
}

export function deleteBlock(editor, pos) {
  const node = blockAt(editor, pos);
  if (!node) return;
  editor.chain().focus().deleteRange({ from: pos, to: pos + node.nodeSize }).run();
}

export function duplicateBlock(editor, pos) {
  const node = blockAt(editor, pos);
  if (!node || node.type.name === "evidenceImage") return; // no file to copy
  const copy = stripIds(node.toJSON());
  editor.chain().focus().insertContentAt(pos + node.nodeSize, copy).run();
}

/**
 * Insert a block next to the one at `pos`, never over it. Returns the position
 * the new block landed at, so callers can chain further inserts after it.
 */
export function insertBlock(editor, pos, content, where = "after") {
  const node = blockAt(editor, pos);
  const at = where === "before" || !node ? pos : pos + node.nodeSize;
  editor.chain().focus().insertContentAt(at, content).run();
  return at;
}

/**
 * Change a block's type, keeping its evidence id so the underlying row is
 * converted instead of being deleted and recreated.
 */
export function convertBlock(editor, pos, target) {
  const node = blockAt(editor, pos);
  if (!node) return;

  const evidenceId = node.attrs?.evidenceId ?? null;
  const name = node.attrs?.name ?? "";

  if (RICH_TARGETS.has(target)) {
    if (!RICH_TEXT_NODES.has(node.type.name)) {
      const blocks = richContentOf(node).map((block) => ({
        ...block,
        attrs: { ...(block.attrs || {}), evidenceId },
      }));
      editor
        .chain()
        .focus()
        .insertContentAt({ from: pos, to: pos + node.nodeSize }, blocks)
        .run();
    }
    applyRichTarget(editor, pos, target);
    return;
  }

  if (target === "note") {
    editor
      .chain()
      .focus()
      .insertContentAt(
        { from: pos, to: pos + node.nodeSize },
        {
          type: "evidenceNote",
          attrs: { evidenceId, name },
          content: richContentOf(node),
        }
      )
      .run();
    return;
  }

  if (target === "source_code" || target === "text") {
    const text = node.textContent || "";
    editor
      .chain()
      .focus()
      .insertContentAt(
        { from: pos, to: pos + node.nodeSize },
        {
          type: "evidenceRaw",
          attrs: { evidenceId, name, fileType: target },
          ...(text ? { content: [{ type: "text", text }] } : {}),
        }
      )
      .run();
  }
}

export const NEW_BLOCKS = {
  paragraph: () => ({ type: "paragraph" }),
  heading1: () => ({ type: "heading", attrs: { level: 1 } }),
  heading2: () => ({ type: "heading", attrs: { level: 2 } }),
  bulletList: () => ({
    type: "bulletList",
    content: [{ type: "listItem", content: [{ type: "paragraph" }] }],
  }),
  orderedList: () => ({
    type: "orderedList",
    content: [{ type: "listItem", content: [{ type: "paragraph" }] }],
  }),
  note: () => ({
    type: "evidenceNote",
    attrs: { evidenceId: null, name: "" },
    content: [{ type: "paragraph" }],
  }),
  source_code: () => ({
    type: "evidenceRaw",
    attrs: { evidenceId: null, name: "", fileType: "source_code" },
  }),
};
