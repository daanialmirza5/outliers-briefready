/**
 * Read a client's brief from a file, entirely in the browser: nothing is uploaded.
 * Text and WhatsApp exports (.txt), emails (.eml), Word (.docx) and PDF.
 */

export const ACCEPT = ".txt,.md,.eml,.docx,.pdf,text/plain,message/rfc822,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document";
const MAX_BYTES = 10 * 1024 * 1024;

export class ImportError extends Error {}

export async function readFileText(file: File): Promise<string> {
  if (file.size > MAX_BYTES) throw new ImportError("That file is over 10 MB. Paste the client's message instead.");
  const name = file.name.toLowerCase();
  let text: string;
  if (name.endsWith(".docx")) text = await docxText(await file.arrayBuffer());
  else if (name.endsWith(".pdf") || file.type === "application/pdf") text = await pdfText(await file.arrayBuffer());
  else if (name.endsWith(".eml") || file.type === "message/rfc822") text = emlText(await file.text());
  else if (name.endsWith(".txt") || name.endsWith(".md") || file.type.startsWith("text/")) text = await file.text();
  else throw new ImportError("This file type isn't supported. Use a .txt, .eml, .docx or .pdf file.");
  text = text.replace(/\r\n?/g, "\n").replace(/[ \t]+\n/g, "\n").replace(/\n{3,}/g, "\n\n").trim();
  if (!text) throw new ImportError("No text found in that file. If it's a scanned image, type or paste the message instead.");
  return text;
}

// ------------------------------------------------------------------ .docx (a zip with word/document.xml)
async function unzipEntry(buf: ArrayBuffer, wanted: string): Promise<string | null> {
  const v = new DataView(buf);
  let eocd = -1;
  for (let i = buf.byteLength - 22; i >= Math.max(0, buf.byteLength - 66000); i--) {
    if (v.getUint32(i, true) === 0x06054b50) {
      eocd = i;
      break;
    }
  }
  if (eocd < 0) return null;
  const count = v.getUint16(eocd + 10, true);
  let p = v.getUint32(eocd + 16, true);
  for (let n = 0; n < count && p + 46 <= buf.byteLength; n++) {
    if (v.getUint32(p, true) !== 0x02014b50) return null;
    const method = v.getUint16(p + 10, true);
    const size = v.getUint32(p + 20, true);
    const nameLen = v.getUint16(p + 28, true);
    const extra = v.getUint16(p + 30, true);
    const comment = v.getUint16(p + 32, true);
    const local = v.getUint32(p + 42, true);
    const name = new TextDecoder().decode(new Uint8Array(buf, p + 46, nameLen));
    if (name === wanted) {
      const start = local + 30 + v.getUint16(local + 26, true) + v.getUint16(local + 28, true);
      const data = new Uint8Array(buf, start, size);
      if (method === 0) return new TextDecoder().decode(data);
      if (method !== 8) return null;
      const stream = new Blob([data]).stream().pipeThrough(new DecompressionStream("deflate-raw"));
      return await new Response(stream).text();
    }
    p += 46 + nameLen + extra + comment;
  }
  return null;
}

const ENTITIES: Record<string, string> = { amp: "&", lt: "<", gt: ">", quot: '"', apos: "'" };
const decodeXml = (s: string) =>
  s.replace(/&(#x?[0-9a-f]+|\w+);/gi, (m, e: string) =>
    e[0] === "#" ? String.fromCodePoint(parseInt(e.slice(e[1] === "x" ? 2 : 1), e[1] === "x" ? 16 : 10)) : (ENTITIES[e] ?? m),
  );

async function docxText(buf: ArrayBuffer): Promise<string> {
  const xml = await unzipEntry(buf, "word/document.xml");
  if (xml === null) throw new ImportError("That Word file couldn't be read. Save it again as .docx, or paste the text.");
  return decodeXml(
    xml
      .replace(/<w:tab\/>/g, "\t")
      .replace(/<w:br[^>]*\/>/g, "\n")
      .replace(/<\/w:p>/g, "\n")
      .replace(/<[^>]+>/g, ""),
  );
}

// ------------------------------------------------------------------ .eml
function decodeQP(s: string) {
  const bytes = s.replace(/=\r?\n/g, "").replace(/=([0-9A-F]{2})/gi, (_, h: string) => String.fromCharCode(parseInt(h, 16)));
  return new TextDecoder().decode(Uint8Array.from(bytes, (c) => c.charCodeAt(0)));
}

function decodePart(headers: string, body: string) {
  if (/content-transfer-encoding:\s*quoted-printable/i.test(headers)) return decodeQP(body);
  if (/content-transfer-encoding:\s*base64/i.test(headers)) {
    try {
      return new TextDecoder().decode(Uint8Array.from(atob(body.replace(/\s+/g, "")), (c) => c.charCodeAt(0)));
    } catch {
      return "";
    }
  }
  return body;
}

function emlText(raw: string): string {
  const src = raw.replace(/\r\n/g, "\n");
  const split = src.indexOf("\n\n");
  const head = split < 0 ? src : src.slice(0, split);
  let body = split < 0 ? "" : src.slice(split + 2);
  const boundary = head.match(/boundary="?([^";\n]+)"?/i)?.[1];
  if (boundary) {
    const parts = body.split(`--${boundary}`);
    const plain = parts.find((p) => /content-type:\s*text\/plain/i.test(p)) ?? parts.find((p) => /content-type:\s*text\/html/i.test(p));
    if (plain) {
      const i = plain.indexOf("\n\n", plain.indexOf("ontent-"));
      const ph = plain.slice(0, i);
      body = decodePart(ph, plain.slice(i + 2));
      if (/text\/html/i.test(ph)) body = body.replace(/<br\s*\/?>|<\/p>/gi, "\n").replace(/<[^>]+>/g, "");
    }
  } else body = decodePart(head, body);
  // drop the quoted earlier thread ("> ..." and "On Mon, ... wrote:")
  const lines = body.split("\n");
  const cut = lines.findIndex((l) => /^On .+wrote:\s*$/.test(l) || /^-{2,}\s*Original Message/i.test(l));
  return (cut >= 0 ? lines.slice(0, cut) : lines).filter((l) => !l.startsWith(">")).join("\n");
}

// ------------------------------------------------------------------ .pdf
async function pdfText(buf: ArrayBuffer): Promise<string> {
  const pdfjs = await import("pdfjs-dist");
  pdfjs.GlobalWorkerOptions.workerSrc = new URL("pdfjs-dist/build/pdf.worker.min.mjs", import.meta.url).toString();
  const doc = await pdfjs.getDocument({ data: new Uint8Array(buf) }).promise;
  const pages: string[] = [];
  for (let i = 1; i <= Math.min(doc.numPages, 30); i++) {
    const content = await (await doc.getPage(i)).getTextContent();
    let line = "";
    const lines: string[] = [];
    for (const it of content.items) {
      if (!("str" in it)) continue;
      line += it.str;
      if (it.hasEOL) {
        lines.push(line);
        line = "";
      }
    }
    if (line) lines.push(line);
    pages.push(lines.join("\n"));
  }
  return pages.join("\n\n");
}
