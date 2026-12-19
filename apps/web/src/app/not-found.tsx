import Link from "next/link";
import { Logo } from "@/components/logo";
import { Button } from "@/components/ui/button";

export default function NotFound() {
  return (
    <main className="mx-auto flex min-h-dvh max-w-lg flex-col items-center justify-center px-4 text-center">
      <Link href="/" className="mb-10 flex items-center gap-2 font-bold tracking-tight">
        <Logo /> BriefReady
      </Link>
      <h1 className="text-2xl font-bold tracking-tight">There is no page at this address</h1>
      <p className="mt-3 text-muted-foreground">Check the link, or start with a client&apos;s message. Your drafts are still saved in this browser.</p>
      <Button className="mt-6" render={<Link href="/" />}>
        Review a client message
      </Button>
    </main>
  );
}