import type { Metadata } from "next";
import { AnswerForm } from "@/components/answer-form";

export const metadata: Metadata = {
  title: "A few questions about your project",
  robots: { index: false, follow: false },
};

export default function AnswerPage() {
  return <AnswerForm />;
}
