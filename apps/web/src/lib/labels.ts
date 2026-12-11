import type { Label } from "./types";

/** One place for label wording, colours and icons, so the UI never relies on colour alone. */
export const LABELS: Record<Label, { name: string; plural: string; hl: string; ink: string; bg: string; hint: string }> = {
  confirmed: {
    name: "Confirmed",
    plural: "Confirmed",
    hl: "hl-ok",
    ink: "text-ok-ink",
    bg: "bg-ok",
    hint: "The client said this clearly. The quote shows their exact words.",
  },
  unclear: {
    name: "Unclear",
    plural: "Unclear",
    hl: "hl-vague",
    ink: "text-vague-ink",
    bg: "bg-vague",
    hint: "The client mentioned it, but the wording can mean different things.",
  },
  missing: {
    name: "Missing",
    plural: "Missing",
    hl: "hl-gap",
    ink: "text-gap-ink",
    bg: "bg-gap",
    hint: "A decision this kind of project needs, which the client never mentioned.",
  },
};

export const STAGES: { key: string; label: string; server: string[] }[] = [
  { key: "mask", label: "Mask personal details", server: ["intake"] },
  { key: "classify", label: "Detect project type", server: ["classify"] },
  { key: "extract", label: "Extract requirements", server: ["extract_rules", "extract_ai"] },
  { key: "verify", label: "Verify every quote", server: ["verify", "retry_ai"] },
  { key: "conflicts", label: "Check for contradictions", server: ["conflicts"] },
  { key: "label", label: "Label and find gaps", server: ["label_gaps"] },
  { key: "rank", label: "Rank client questions", server: ["rank"] },
  { key: "brief", label: "Write the brief", server: ["compose"] },
];
