export function renderMarkdown(text) {
  if (!text) return "";
  // Escape HTML
  let html = text
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;");
  // Fenced code blocks ```...```
  html = html.replace(
    /```([\s\S]*?)```/g,
    '<pre class="px-3 py-2 rounded bg-muted border border-border font-mono text-xs text-foreground overflow-x-auto my-2">$1</pre>'
  );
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
  // Process lines for lists
  const lines = html.split("\n");
  const result = [];
  let inOl = false;
  let inUl = false;
  for (const line of lines) {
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
      result.push(line);
    }
  }
  if (inOl) result.push("</ol>");
  if (inUl) result.push("</ul>");
  return result.join("\n");
}
