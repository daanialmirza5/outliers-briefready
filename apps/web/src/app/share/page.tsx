import type { Metadata } from "next";
import { ShareView } from "@/components/share-view";

export const metadata: Metadata = {
  title: "Shared project brief | BriefReady",
  robots: { index: false, follow: false },
};

export default function SharePage() {
  return <ShareView />;
}
