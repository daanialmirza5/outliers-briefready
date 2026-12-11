import { ImageResponse } from "next/og";

export const alt = "BriefReady: a client message with its confirmed, unclear and missing points marked";
export const size = { width: 1200, height: 630 };
export const contentType = "image/png";

const INK = "#141a24";
const OK = "#b8f2c9";
const VAGUE = "#ffe76a";
const GAP = "#a3194b";

function Mark({ children, bg }: { children: string; bg: string }) {
  return <span style={{ background: bg, padding: "0 10px", borderRadius: 8, margin: "0 6px" }}>{children}</span>;
}

export default function OpengraphImage() {
  return new ImageResponse(
    (
      <div style={{ width: "100%", height: "100%", display: "flex", flexDirection: "column", justifyContent: "space-between", background: "#f2f4f6", color: INK, padding: 72 }}>
        <div style={{ display: "flex", alignItems: "center", gap: 18, fontSize: 40, fontWeight: 700 }}>
          <div style={{ width: 52, height: 52, borderRadius: 12, background: INK, display: "flex", alignItems: "center", justifyContent: "center", color: "#f2f4f6", fontSize: 30 }}>B</div>
          BriefReady
        </div>
        <div style={{ display: "flex", flexWrap: "wrap", alignItems: "center", fontSize: 58, lineHeight: 1.45, fontWeight: 600 }}>
          “Need a<Mark bg={VAGUE}>modern</Mark>website for my<Mark bg={OK}>cafe</Mark>
          <Mark bg={VAGUE}>quickly</Mark>, budget is<Mark bg={VAGUE}>flexible</Mark>”
        </div>
        <div style={{ display: "flex", gap: 40, fontSize: 30, fontWeight: 600 }}>
          <span style={{ color: "#0e6b3a" }}>1 confirmed</span>
          <span style={{ color: "#7a5600" }}>3 unclear</span>
          <span style={{ color: GAP }}>12 missing</span>
          <span style={{ marginLeft: "auto", color: "#5b6472", fontWeight: 500 }}>Every point quoted. Nothing assumed.</span>
        </div>
      </div>
    ),
    size,
  );
}
