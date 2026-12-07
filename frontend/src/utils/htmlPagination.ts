import { escapeHtml } from "./htmlFormat";

interface HtmlBlock {
  html: string;
  len: number;
}

function collectBlocks(html: string): HtmlBlock[] {
  const doc = new DOMParser().parseFromString(html, "text/html");
  const blocks: HtmlBlock[] = [];
  for (const node of Array.from(doc.body.childNodes)) {
    if (node.nodeType === Node.ELEMENT_NODE) {
      const el = node as Element;
      blocks.push({ html: el.outerHTML, len: (el.textContent || "").length });
    } else if (node.nodeType === Node.TEXT_NODE) {
      const text = (node.textContent || "").trim();
      if (text) blocks.push({ html: `<p>${escapeHtml(text)}</p>`, len: text.length });
    }
  }
  return blocks;
}

export function splitHtmlIntoPages(html: string, maxChars = 1800): string[] {
  if (!html.trim()) return ["<p></p>"];
  const blocks = collectBlocks(html);
  const pages: string[] = [];
  let curHtml: string[] = [];
  let curLen = 0;
  for (const block of blocks) {
    if (curLen > 0 && curLen + block.len > maxChars) {
      pages.push(curHtml.join(""));
      curHtml = [];
      curLen = 0;
    }
    curHtml.push(block.html);
    curLen += block.len;
  }
  if (curHtml.length) pages.push(curHtml.join(""));
  return pages.length ? pages : ["<p></p>"];
}

export function isEffectivelyEmptyHtml(html: string): boolean {
  if (!html.trim()) return true;
  const doc = new DOMParser().parseFromString(html, "text/html");
  const text = (doc.body.textContent || "").replace(/\u00a0/g, " ").trim();
  return text.length === 0;
}

export function joinPagesHtml(pages: string[]): string {
  return pages.filter((page) => !isEffectivelyEmptyHtml(page)).join("\n");
}

export function htmlToText(html: string): string {
  if (!html.trim()) return "";
  const doc = new DOMParser().parseFromString(html, "text/html");
  const parts: string[] = [];
  for (const node of Array.from(doc.body.childNodes)) {
    const text = (node.textContent || "").replace(/\u00a0/g, " ").trim();
    if (text) parts.push(text);
  }
  return parts.join("\n\n");
}
