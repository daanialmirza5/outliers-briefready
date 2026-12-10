import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // The Docker image runs Next's standalone server; Vercel builds use its own output.
  output: process.env.NEXT_OUTPUT === "standalone" ? "standalone" : undefined,
};

export default nextConfig;
