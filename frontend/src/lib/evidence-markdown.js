/**
 * Markdown <-> ProseMirror/Tiptap conversion for evidence text.
 *
 * The dialect is deliberately narrow and is dictated by the two consumers that
 * must agree with this file:
 *
 *  - the console preview, `renderMarkdown` in ./markdown.js, a hand-rolled
 *    renderer that only matches `- ` bullets, `1. ` ordered items, `#` headings
 *    and fenced code;
 *  - the report, Python-Markdown with the tables/fenced_code/nl2br/sane_lists
 *    extensions (see backend/secmatrix/services/report_generator.py).
 *
 * Hence: `- ` for bullets, four spaces per nesting level (sane_lists uses
 * tab_length=4, and two spaces would be read as a lazy continuation on the
 * server), a blank line before a list, and a single newline inside a paragraph
 * for a hard break (nl2br turns it into <br>).
 *
 * Nothing is escaped on the way out. Users have been typing this Markdown by
 * hand into textareas until now, and escaping would rewrite their text the
 * first time they open the editor.
 */

const INDENT = "    ";

/* ---------------------------------------------------------------- inline -- */

// Non-global on purpose: these are exec'd repeatedly and must not keep state.
const INLINE_RULES = [
  { re: /`([^`\n]+)`/, mark: () => ({ type: "code" }), verbatim: true },
  {
    re: /\[([^\]\n]+)\]\(([^)\s]+)\)/,
    mark: (m) => ({ type: "link", attrs: { href: m[2] } }),
  },
  { re: /\*\*([^*\n]+)\*\*/, mark: () => ({ type: "bold" }) },
  { re: /\*([^*\n]+)\*/, mark: () => ({ type: "italic" }) },
];

const MARK_WRAPPERS = {
  code: ["`", "`"],
  italic: ["*", "*"],
  bold: ["**", "**"],
};

function parseInline(text) {
  const nodes = [];
  let rest = text;

  while (rest.length > 0) {
    let best = null;
    for (const rule of INLINE_RULES) {
      const match = rule.re.exec(rest);
      if (match && (best === null || match.index < best.match.index)) {
        best = { rule, match };
      }
    }

    if (!best) {
      nodes.push({ type: "text", text: rest });
      break;
    }

    const { rule, match } = best;
    if (match.index > 0) {
      nodes.push({ type: "text", text: rest.slice(0, match.index) });
    }

    const inner = rule.verbatim
      ? [{ type: "text", text: match[1] }]
      : parseInline(match[1]);
    const mark = rule.mark(match);
    for (const node of inner) {
      node.marks = [...(node.marks || []), mark];
    }
    nodes.push(...inner);
    rest = rest.slice(match.index + match[0].length);
  }

  return nodes.filter((n) => n.text !== "");
}

function markKey(marks) {
  return (marks || [])
    .map((m) => (m.type === "link" ? `link:${m.attrs?.href}` : m.type))
    .join("|");
}

/** Merge adjacent text nodes that carry the same marks, so `**a****b**`
 *  never happens. */
function mergeText(nodes) {
  const out = [];
  for (const node of nodes) {
    const prev = out[out.length - 1];
    if (
      prev &&
      prev.type === "text" &&
      node.type === "text" &&
      markKey(prev.marks) === markKey(node.marks)
    ) {
      prev.text += node.text;
    } else {
      out.push({ ...node });
    }
  }
  return out;
}

function serializeInline(content) {
  return mergeText(content || [])
    .map((node) => {
      if (node.type === "hardBreak") return "\n";
      if (node.type !== "text") return "";

      let text = node.text || "";
      const marks = node.marks || [];
      // Innermost first, link last, so `[**x**](url)` and not `**[x](url)**`.
      for (const type of ["code", "italic", "bold"]) {
        if (marks.some((m) => m.type === type)) {
          const [open, close] = MARK_WRAPPERS[type];
          text = `${open}${text}${close}`;
        }
      }
      const link = marks.find((m) => m.type === "link");
      if (link) text = `[${text}](${link.attrs?.href || ""})`;
      return text;
    })
    .join("");
}

/* ------------------------------------------------------------ doc -> md --- */

function serializeListItem(item, ordered, index, depth) {
  const marker = ordered ? `${index + 1}. ` : "- ";
  const pad = INDENT.repeat(depth);
  const lines = [];

  (item.content || []).forEach((child, childIdx) => {
    if (child.type === "bulletList" || child.type === "orderedList") {
      lines.push(serializeList(child, depth + 1));
      return;
    }
    const text = serializeInline(child.content);
    lines.push(childIdx === 0 ? `${pad}${marker}${text}` : `${pad}${INDENT}${text}`);
  });

  if (lines.length === 0) lines.push(`${pad}${marker}`);
  return lines.join("\n");
}

function serializeList(node, depth) {
  const ordered = node.type === "orderedList";
  return (node.content || [])
    .map((item, idx) => serializeListItem(item, ordered, idx, depth))
    .join("\n");
}

function serializeBlock(node) {
  switch (node.type) {
    case "heading": {
      const level = Math.min(6, Math.max(1, node.attrs?.level || 1));
      return `${"#".repeat(level)} ${serializeInline(node.content)}`;
    }
    case "codeBlock": {
      const lang = node.attrs?.language || "";
      const text = (node.content || []).map((n) => n.text || "").join("");
      return `\`\`\`${lang}\n${text}\n\`\`\``;
    }
    case "bulletList":
    case "orderedList":
      return serializeList(node, 0);
    case "paragraph":
    default:
      return serializeInline(node.content);
  }
}

/**
 * Turn a run of top-level nodes into the Markdown stored in a body_text (or
 * note) evidence.
 */
export function nodesToMarkdown(nodes) {
  return (nodes || [])
    .map(serializeBlock)
    .join("\n\n")
    .replace(/[ \t]+$/gm, "")
    .trim();
}

/* ------------------------------------------------------------ md -> doc --- */

const FENCE_RE = /^```(\S*)\s*$/;
const HEADING_RE = /^(#{1,6})\s+(.*)$/;
const BULLET_RE = /^(\s*)-\s+(.*)$/;
const ORDERED_RE = /^(\s*)(\d+)\.\s+(.*)$/;

function paragraph(lines) {
  const content = [];
  lines.forEach((line, idx) => {
    if (idx > 0) content.push({ type: "hardBreak" });
    content.push(...parseInline(line));
  });
  return { type: "paragraph", ...(content.length ? { content } : {}) };
}

/** Indentation in levels. Four spaces is what we emit; two is tolerated so
 *  text typed by hand in the old textarea still nests as the user meant. */
function indentLevel(spaces) {
  const width = spaces.replace(/\t/g, INDENT).length;
  return width >= 4 ? Math.floor(width / 4) : width >= 2 ? 1 : 0;
}

function buildList(items) {
  // items: [{ level, ordered, text }] in document order.
  const root = {
    type: items[0].ordered ? "orderedList" : "bulletList",
    content: [],
  };
  const stack = [root]; // stack[i] is the open list at nesting level i

  for (const item of items) {
    // A line can only ever go one level deeper than the previous one.
    let level = Math.min(item.level, stack.length);

    if (level < stack.length - 1) {
      stack.length = level + 1; // dedent
    } else if (level > stack.length - 1) {
      const parent = stack[stack.length - 1];
      const parentItem = parent.content[parent.content.length - 1];
      if (parentItem) {
        const nested = {
          type: item.ordered ? "orderedList" : "bulletList",
          content: [],
        };
        parentItem.content.push(nested);
        stack.push(nested);
      } else {
        level = stack.length - 1; // nothing to nest under
      }
    }

    stack[stack.length - 1].content.push({
      type: "listItem",
      content: [paragraph([item.text])],
    });
  }

  return root;
}

/**
 * Parse the Markdown of a text evidence into top-level Tiptap nodes.
 */
export function markdownToNodes(markdown) {
  const lines = String(markdown ?? "").replace(/\r\n?/g, "\n").split("\n");
  const nodes = [];
  let paragraphLines = [];
  let listItems = [];

  const flushParagraph = () => {
    if (paragraphLines.length) {
      nodes.push(paragraph(paragraphLines));
      paragraphLines = [];
    }
  };
  const flushList = () => {
    if (listItems.length) {
      nodes.push(buildList(listItems));
      listItems = [];
    }
  };
  const flushAll = () => {
    flushParagraph();
    flushList();
  };

  for (let i = 0; i < lines.length; i += 1) {
    const line = lines[i];

    const fence = line.match(FENCE_RE);
    if (fence) {
      flushAll();
      const body = [];
      i += 1;
      while (i < lines.length && !FENCE_RE.test(lines[i])) {
        body.push(lines[i]);
        i += 1;
      }
      const text = body.join("\n");
      nodes.push({
        type: "codeBlock",
        attrs: { language: fence[1] || null },
        ...(text ? { content: [{ type: "text", text }] } : {}),
      });
      continue;
    }

    if (line.trim() === "") {
      flushAll();
      continue;
    }

    const heading = line.match(HEADING_RE);
    if (heading) {
      flushAll();
      const level = Math.min(6, heading[1].length);
      const content = parseInline(heading[2]);
      nodes.push({
        type: "heading",
        attrs: { level },
        ...(content.length ? { content } : {}),
      });
      continue;
    }

    const ordered = line.match(ORDERED_RE);
    const bullet = line.match(BULLET_RE);
    if (ordered || bullet) {
      flushParagraph();
      const level = indentLevel((ordered || bullet)[1]);
      // A bulleted list following a numbered one (or vice versa) at the same
      // level is a new list, not a continuation.
      if (
        listItems.length &&
        level === 0 &&
        listItems[0].ordered !== Boolean(ordered)
      ) {
        flushList();
      }
      listItems.push({
        level,
        ordered: Boolean(ordered),
        text: ordered ? ordered[3] : bullet[2],
      });
      continue;
    }

    flushList();
    paragraphLines.push(line);
  }

  flushAll();
  return nodes.length ? nodes : [{ type: "paragraph" }];
}
