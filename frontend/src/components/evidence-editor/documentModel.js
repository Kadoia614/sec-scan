import { markdownToNodes, nodesToMarkdown } from "../../lib/evidence-markdown";

/**
 * Maps the evidence list of a scenario to a single editable document and back.
 *
 * Rule that makes the mapping stable: **one body_text evidence per contiguous
 * run of rich-text blocks**. An image, note, code or opaque block ends the run.
 * Every rich-text node carries the id of the evidence it was loaded from, so a
 * run gives its text back to that same evidence instead of churning rows on
 * every save. Splitting a run (inserting an image in the middle) keeps the id
 * on the first half and creates one new evidence for the second.
 */

const RICH_TEXT_NODES = new Set([
  "paragraph",
  "heading",
  "bulletList",
  "orderedList",
  "codeBlock",
]);

const RAW_TYPES = new Set(["source_code", "text"]);
const TEXT_TYPES = new Set(["body_text", "note", "source_code", "text"]);

export const BLOCK_LABELS = {
  body_text: "Texto",
  note: "Nota",
  source_code: "Código",
  text: "Arquivo texto",
  image: "Imagem",
  other: "Arquivo",
};

function opaqueNode(block, reason) {
  return {
    type: "evidenceOpaque",
    attrs: {
      evidenceId: block.id,
      name: block.name || "",
      fileName: block.file_name || "",
      fileType: block.file_type,
      reason,
    },
  };
}

/** Build the Tiptap document from the API payload of `evidences/document/`. */
export function buildDocument(apiBlocks) {
  const content = [];
  const sources = new Map();

  for (const block of apiBlocks || []) {
    sources.set(block.id, block);

    if (!block.editable) {
      const reason = block.detection
        ? "detection"
        : block.truncated
        ? "truncated"
        : "unsupported";
      content.push(opaqueNode(block, reason));
      continue;
    }

    if (block.file_type === "body_text") {
      const nodes = markdownToNodes(block.content || "");
      for (const node of nodes) {
        node.attrs = { ...(node.attrs || {}), evidenceId: block.id };
      }
      content.push(...nodes);
      continue;
    }

    if (block.file_type === "note") {
      content.push({
        type: "evidenceNote",
        attrs: { evidenceId: block.id, name: block.name || "" },
        content: markdownToNodes(block.content || ""),
      });
      continue;
    }

    if (RAW_TYPES.has(block.file_type)) {
      const text = block.content || "";
      content.push({
        type: "evidenceRaw",
        attrs: {
          evidenceId: block.id,
          name: block.name || "",
          fileType: block.file_type,
        },
        ...(text ? { content: [{ type: "text", text }] } : {}),
      });
      continue;
    }

    if (block.file_type === "image") {
      content.push({
        type: "evidenceImage",
        attrs: {
          evidenceId: block.id,
          src: block.image_url,
          name: block.name || "",
          fileName: block.file_name || "",
        },
      });
      continue;
    }

    content.push(opaqueNode(block, "unsupported"));
  }

  if (content.length === 0) content.push({ type: "paragraph" });

  return { doc: { type: "doc", content }, sources };
}

/**
 * Markdown of every body_text run exactly as it came out of `buildDocument`.
 * Comparing against it at save time lets an untouched run be written back with
 * its original bytes, so opening the editor and saving changes nothing.
 */
export function baselineMarkdown(doc, sources) {
  const baseline = new Map();
  for (const { id, nodes } of richTextRuns(doc.content || [])) {
    if (id && sources.get(id)?.file_type === "body_text") {
      baseline.set(id, nodesToMarkdown(nodes));
    }
  }
  return baseline;
}

function* richTextRuns(nodes) {
  let run = [];
  const flush = function* () {
    if (run.length) {
      const id = run.map((n) => n.attrs?.evidenceId).find(Boolean) || null;
      yield { id, nodes: run };
      run = [];
    }
  };

  for (const node of nodes) {
    if (RICH_TEXT_NODES.has(node.type)) {
      run.push(node);
    } else {
      yield* flush();
    }
  }
  yield* flush();
}

function rawText(node) {
  return (node.content || []).map((n) => n.text || "").join("");
}

/**
 * Turn the edited document into the ordered block list the save endpoint
 * expects. `sources` and `baseline` come from the load step.
 */
export function extractBlocks(doc, sources, baseline) {
  const blocks = [];
  // anchors[i] = indices of the top-level nodes that produced blocks[i]. The
  // autosave uses them to stamp the ids of newly created evidences back onto
  // the document without reloading it, which would move the caret.
  const anchors = [];
  const claimed = new Set();
  let run = [];
  let runIndices = [];

  // A text block may only reuse the row of another text evidence — never an
  // image's, which would overwrite the file with Markdown. Reusing across text
  // types is what makes "alterar tipo" keep the evidence instead of recreating
  // it; the backend converts the row via `file_type`.
  const claim = (nodes) => {
    for (const node of nodes) {
      const id = node.attrs?.evidenceId;
      if (!id || claimed.has(id)) continue;
      if (!TEXT_TYPES.has(sources.get(id)?.file_type)) continue;
      claimed.add(id);
      return id;
    }
    return null;
  };

  const claimImage = (node) => {
    const id = node.attrs?.evidenceId;
    if (!id || claimed.has(id)) return null;
    if (sources.get(id)?.file_type !== "image") return null;
    claimed.add(id);
    return id;
  };

  const push = (block, indices) => {
    blocks.push(block);
    anchors.push(indices);
  };

  const flushRun = () => {
    if (run.length === 0) return;
    const nodes = run;
    const indices = runIndices;
    run = [];
    runIndices = [];

    const markdown = nodesToMarkdown(nodes);
    if (markdown.trim() === "") return; // empty run: nothing to store

    const id = claim(nodes);
    if (id === null) {
      push({ id: null, file_type: "body_text", name: "", content: markdown }, indices);
      return;
    }

    // Untouched run: hand back the exact bytes that were loaded.
    const content =
      baseline.get(id) === markdown ? sources.get(id).content ?? markdown : markdown;
    push({ id, file_type: "body_text", content }, indices);
  };

  (doc.content || []).forEach((node, index) => {
    if (RICH_TEXT_NODES.has(node.type)) {
      run.push(node);
      runIndices.push(index);
      return;
    }
    flushRun();

    const attrs = node.attrs || {};

    if (node.type === "evidenceNote") {
      push(
        {
          id: claim([node]),
          file_type: "note",
          name: attrs.name || "",
          content: nodesToMarkdown(node.content || []),
        },
        [index]
      );
      return;
    }

    if (node.type === "evidenceRaw") {
      const fileType = RAW_TYPES.has(attrs.fileType) ? attrs.fileType : "source_code";
      push(
        {
          id: claim([node]),
          file_type: fileType,
          name: attrs.name || "",
          content: rawText(node),
        },
        [index]
      );
      return;
    }

    if (node.type === "evidenceImage") {
      // An image cannot be recreated from the document — it has no file. A
      // copy-pasted duplicate is dropped rather than silently losing the
      // original, and the UI does not offer "duplicar" for images.
      const id = claimImage(node);
      if (id) push({ id, name: attrs.name || "" }, [index]);
      return;
    }

    if (node.type === "evidenceOpaque") {
      const id = attrs.evidenceId;
      if (id && !claimed.has(id)) {
        claimed.add(id);
        push({ id, keep: true }, [index]);
      }
    }
  });

  flushRun();

  return { blocks, anchors, knownIds: Array.from(sources.keys()) };
}
