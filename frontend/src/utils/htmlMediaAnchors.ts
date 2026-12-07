export interface MediaAttachment {
  anchor: string;
  html: string;
  kind: "img" | "table";
}

const norm = (s: string | null | undefined): string => (s ?? "").replace(/\s+/g, " ").trim();

function cleanMediaHtml(el: Element): string {
  const clone = el.cloneNode(true) as Element;
  clone.querySelectorAll("script").forEach((s) => s.remove());
  for (const node of [clone, ...Array.from(clone.querySelectorAll("*"))]) {
    for (const attr of Array.from(node.attributes)) {
      const name = attr.name.toLowerCase();
      if (
        name.startsWith("on") ||
        ((name === "src" || name === "href") && /^\s*javascript:/i.test(attr.value))
      ) {
        node.removeAttribute(attr.name);
      }
    }
  }
  return clone.outerHTML;
}

export function extractMediaAttachments(documentHtml?: string | null): MediaAttachment[] {
  if (!documentHtml || (!documentHtml.includes("<img") && !documentHtml.includes("<table"))) {
    return [];
  }
  if (typeof DOMParser === "undefined") return [];

  const doc = new DOMParser().parseFromString(documentHtml, "text/html");
  const out: MediaAttachment[] = [];
  let lastText = "";

  for (const el of Array.from(doc.body.children)) {
    const tag = el.tagName;
    if (tag === "TABLE") {
      out.push({ anchor: lastText, html: cleanMediaHtml(el), kind: "table" });
      continue;
    }
    if (tag === "IMG") {
      out.push({ anchor: lastText, html: cleanMediaHtml(el), kind: "img" });
      continue;
    }
    const txt = norm(el.textContent);
    if (tag === "P" && !txt && el.querySelector("img")) {
      out.push({ anchor: lastText, html: cleanMediaHtml(el), kind: "img" });
      continue;
    }
    if (txt) lastText = txt.slice(-80);
    for (const media of Array.from(el.querySelectorAll("table, img"))) {
      if (media.parentElement?.closest("table")) continue;
      const kind = media.tagName === "TABLE" ? "table" : "img";
      out.push({ anchor: lastText, html: cleanMediaHtml(media), kind });
    }
  }

  return out;
}
