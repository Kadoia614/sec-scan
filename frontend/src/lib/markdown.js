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
  // Links [text](url)
  html = html.replace(
    /\[([^\]]+)\]\((https?:\/\/[^)]+)\)/g,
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
