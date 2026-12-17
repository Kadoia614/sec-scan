/** A whole line between quotes, with no quote of its own inside. Kept in sync
 *  with `_quoted_lines_to_blockquote` in report_generator.py. */
export const QUOTED_LINE_RE = /^\s*(?:"[^"]+"|“[^”]+”)\s*$/;

const headingClasses = [
  "text-lg font-bold text-foreground mt-3 mb-1",
  "text-base font-bold text-foreground mt-3 mb-1",
  "text-sm font-bold text-foreground mt-2 mb-1",
  "text-sm font-semibold text-foreground mt-2 mb-1",
  "text-xs font-semibold text-foreground mt-2 mb-1",
  "text-xs font-semibold text-muted-foreground mt-2 mb-1",
];

export function renderMarkdown(text) {
  if (!text) return "";
  // Escape HTML
  let html = text
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;");
  // Extract fenced code blocks to protect from line processing
  const codeBlocks = [];
  html = html.replace(/```([\s\S]*?)```/g, (_, code) => {
    const idx = codeBlocks.length;
    codeBlocks.push(
      `<pre class="px-3 py-2 rounded bg-muted border border-border font-mono text-xs text-foreground overflow-x-auto my-2">${code}</pre>`
    );
    return `\x00CODEBLOCK${idx}\x00`;
  });
  // Inline code `...`
  html = html.replace(
    /`([^`]+)`/g,
    '<code class="px-1.5 py-0.5 rounded bg-muted border border-border font-mono text-xs text-foreground">$1</code>'
  );
  // Bold **text**
  html = html.replace(
    /\*\*([^*]+)\*\*/g,
    '<strong>$1</strong>'
  );
  // Italic *text* / _text_ — bold ran first, so any leftover asterisk is an
  // emphasis marker. The underscore form requires word boundaries so that
  // snake_case identifiers are left alone.
  html = html.replace(/\*([^*\n]+)\*/g, "<em>$1</em>");
  html = html.replace(/(^|[\s(])_([^_\n]+)_(?=$|[\s.,;:!?)])/g, "$1<em>$2</em>");
  // Links [text](url). The URL is placed inside the href attribute without
  // further escaping, so it must not contain a character that could end the
  // attribute and inject new ones (stored XSS). The character class therefore
  // excludes the quotes, angle brackets and whitespace that an attacker would
  // need to break out of href="...", on top of the ")" that ends the link.
  // These are not valid in a real URL anyway (they must be percent-encoded).
  html = html.replace(
    /\[([^\]]+)\]\((https?:\/\/[^)\s"'<>`]+)\)/g,
    '<a href="$2" target="_blank" rel="noopener noreferrer" class="text-blue-400 hover:text-blue-300 underline transition-colors">$1</a>'
  );
  // Process lines for nested lists and line breaks
  const lines = html.split("\n");
  const result = [];
  // Stack tracks open lists: each entry is { type: 'ul'|'ol', indent }
  const stack = [];

  const getIndent = (line) => {
    const m = line.match(/^(\s*)/);
    return m ? m[1].length : 0;
  };

  const closeListsToIndent = (targetIndent) => {
    while (stack.length > 0 && stack[stack.length - 1].indent >= targetIndent) {
      const item = stack.pop();
      result.push(item.type === "ol" ? "</ol>" : "</ul>");
    }
  };

  const closeAllLists = () => {
    while (stack.length > 0) {
      const item = stack.pop();
      result.push(item.type === "ol" ? "</ol>" : "</ul>");
    }
  };

  for (const line of lines) {
    // Preserve code block placeholders as-is
    if (line.includes("\x00CODEBLOCK")) {
      closeAllLists();
      result.push(line);
      continue;
    }

    // A line that is nothing but a quoted sentence reads as a citation. The
    // report renders it as a block quote, so the preview must match. Tags are
    // stripped for the test only, so a quote containing a link or bold text
    // still counts. A line with several quoted fragments does not.
    if (QUOTED_LINE_RE.test(line.replace(/<[^>]*>/g, ""))) {
      closeAllLists();
      // The quotes are the marker, not content: the citation styling replaces
      // them. Removing the first and the last one (rather than slicing the
      // ends) keeps a citation that begins or ends with bold text or a link
      // intact, since those carry tags — and quotes inside an href — around it.
      const inner = line
        .trim()
        .replace(/["“]/, "")
        .replace(/["”](?![\s\S]*["”])/, "");
      result.push(
        `<blockquote class="my-2 border-l-2 border-border bg-muted/40 px-3 py-2 font-semibold text-foreground">${inner}</blockquote>`
      );
      continue;
    }

    // Headings — the report renders them (Python-Markdown handles # natively),
    // so the console preview has to as well.
    const headingMatch = line.match(/^(#{1,6})\s+(.*)$/);
    if (headingMatch) {
      closeAllLists();
      const level = headingMatch[1].length;
      const cls = headingClasses[level - 1];
      result.push(`<h${level} class="${cls}">${headingMatch[2]}</h${level}>`);
      continue;
    }

    const olMatch = line.match(/^(\s*)(\d+)\.\s+(.*)/);
    const ulMatch = line.match(/^(\s*)-\s+(.*)/);

    if (olMatch) {
      const indent = olMatch[1].length;
      const content = olMatch[3];

      // Close deeper or same-level lists of different type
      while (stack.length > 0) {
        const top = stack[stack.length - 1];
        if (top.indent > indent || (top.indent === indent && top.type !== "ol")) {
          stack.pop();
          result.push(top.type === "ol" ? "</ol>" : "</ul>");
        } else {
          break;
        }
      }

      // Open new list if needed
      if (stack.length === 0 || stack[stack.length - 1].indent < indent) {
        const ml = indent > 0 ? ` style="margin-left:${Math.min(indent, 8) * 0.5}rem"` : "";
        result.push(`<ol class="list-decimal list-inside space-y-0.5"${ml}>`);
        stack.push({ type: "ol", indent });
      }

      result.push(`<li>${content}</li>`);
    } else if (ulMatch) {
      const indent = ulMatch[1].length;
      const content = ulMatch[2];

      while (stack.length > 0) {
        const top = stack[stack.length - 1];
        if (top.indent > indent || (top.indent === indent && top.type !== "ul")) {
          stack.pop();
          result.push(top.type === "ol" ? "</ol>" : "</ul>");
        } else {
          break;
        }
      }

      if (stack.length === 0 || stack[stack.length - 1].indent < indent) {
        const ml = indent > 0 ? ` style="margin-left:${Math.min(indent, 8) * 0.5}rem"` : "";
        result.push(`<ul class="list-disc list-inside space-y-0.5"${ml}>`);
        stack.push({ type: "ul", indent });
      }

      result.push(`<li>${content}</li>`);
    } else {
      closeAllLists();
      if (line.trim() === "") {
        result.push('<div class="h-2"></div>');
      } else {
        result.push(line + "<br>");
      }
    }
  }
  closeAllLists();

  // Restore code blocks and clean trailing <br>
  let output = result.join("\n").replace(/<br>\n*$/, "");
  output = output.replace(/\x00CODEBLOCK(\d+)\x00/g, (_, idx) => codeBlocks[idx]);
  return output;
}
