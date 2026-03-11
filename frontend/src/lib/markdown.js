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
  // Process lines for lists and line breaks
  const lines = html.split("\n");
  const result = [];
  let inOl = false;
  let inUl = false;
  for (const line of lines) {
    // Preserve code block placeholders as-is
    if (line.includes("\x00CODEBLOCK")) {
      if (inOl) { result.push("</ol>"); inOl = false; }
      if (inUl) { result.push("</ul>"); inUl = false; }
      result.push(line);
      continue;
    }
    const olMatch = line.match(/^\s*(\d+)\.\s+(.*)/);
    const ulMatch = line.match(/^\s*-\s+(.*)/);
    if (olMatch) {
      if (!inOl) { if (inUl) { result.push("</ul>"); inUl = false; } result.push('<ol class="list-decimal list-inside space-y-0.5">'); inOl = true; }
      result.push(`<li>${olMatch[2]}</li>`);
    } else if (ulMatch) {
      if (!inUl) { if (inOl) { result.push("</ol>"); inOl = false; } result.push('<ul class="list-disc list-inside space-y-0.5">'); inUl = true; }
      result.push(`<li>${ulMatch[1]}</li>`);
    } else {
      if (inOl) { result.push("</ol>"); inOl = false; }
      if (inUl) { result.push("</ul>"); inUl = false; }
      if (line.trim() === "") {
        result.push('<div class="h-2"></div>');
      } else {
        result.push(line + "<br>");
      }
    }
  }
  if (inOl) result.push("</ol>");
  if (inUl) result.push("</ul>");
  // Restore code blocks and clean trailing <br>
  let output = result.join("\n").replace(/<br>\n*$/, "");
  output = output.replace(/\x00CODEBLOCK(\d+)\x00/g, (_, idx) => codeBlocks[idx]);
  return output;
}
