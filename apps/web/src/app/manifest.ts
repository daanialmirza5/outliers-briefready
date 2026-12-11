import type { MetadataRoute } from "next";

/**
 * Installable app. On Android, once installed, BriefReady appears in the share sheet:
 * share a message, or export a WhatsApp chat, to BriefReady and it opens with the text
 * already in the box (see lib/shared-text.ts and public/sw.js).
 */
export default function manifest(): MetadataRoute.Manifest {
  return {
    id: "/",
    name: "BriefReady",
    short_name: "BriefReady",
    description: "Turn a vague client request into a clear brief, with the client's exact words quoted.",
    start_url: "/",
    scope: "/",
    display: "standalone",
    background_color: "#f2f4f6",
    theme_color: "#f2f4f6",
    categories: ["productivity", "business"],
    icons: [
      { src: "/icons/icon-192.png", sizes: "192x192", type: "image/png", purpose: "any" },
      { src: "/icons/icon-512.png", sizes: "512x512", type: "image/png", purpose: "any" },
      { src: "/icons/maskable-512.png", sizes: "512x512", type: "image/png", purpose: "maskable" },
    ],
    share_target: {
      action: "/receive",
      method: "POST",
      enctype: "multipart/form-data",
      params: {
        title: "title",
        text: "text",
        url: "url",
        files: [
          {
            name: "file",
            accept: [
              "text/plain",
              ".txt",
              "application/pdf",
              ".pdf",
              "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
              ".docx",
              "message/rfc822",
              ".eml",
            ],
          },
        ],
      },
    },
  };
}
