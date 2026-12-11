import type { Metadata, Viewport } from "next";
import { Bricolage_Grotesque, Source_Serif_4 } from "next/font/google";
import { ThemeProvider } from "next-themes";
import { Toaster } from "sonner";
import { SwRegister } from "@/components/sw-register";
import { TooltipProvider } from "@/components/ui/tooltip";
import "./globals.css";

const bricolage = Bricolage_Grotesque({
  variable: "--font-bricolage",
  subsets: ["latin"],
  display: "swap",
});

const sourceSerif = Source_Serif_4({
  variable: "--font-source-serif",
  subsets: ["latin"],
  style: ["normal", "italic"],
  display: "swap",
});

export const metadata: Metadata = {
  title: "BriefReady: turn a vague client request into a clear brief",
  description:
    "Paste a client message. See what's confirmed, what's unclear and what's missing, with the client's exact words quoted. Get an editable brief, a checklist and the questions to ask.",
  metadataBase: new URL(process.env.NEXT_PUBLIC_SITE_URL ?? "https://outliers-briefready.vercel.app"),
  applicationName: "BriefReady",
  appleWebApp: { capable: true, title: "BriefReady", statusBarStyle: "default" },
  icons: { apple: "/icons/apple-touch-icon.png" },
  openGraph: {
    title: "BriefReady",
    description: "Turn a vague client request into a clear, evidence-backed project brief.",
    type: "website",
  },
};

export const viewport: Viewport = {
  themeColor: [
    { media: "(prefers-color-scheme: light)", color: "#edf0f6" },
    { media: "(prefers-color-scheme: dark)", color: "#0b1020" },
  ],
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en" suppressHydrationWarning>
      <body className={`${bricolage.variable} ${sourceSerif.variable}`}>
        <div className="light-field" aria-hidden="true" />
        <ThemeProvider attribute="class" defaultTheme="light" enableSystem disableTransitionOnChange>
          <TooltipProvider delay={250}>{children}</TooltipProvider>
          <Toaster position="bottom-center" richColors closeButton />
        </ThemeProvider>
        <SwRegister />
      </body>
    </html>
  );
}
