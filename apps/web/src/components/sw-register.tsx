"use client";

import { useEffect } from "react";

/** Registers /sw.js in production so the app can be installed and receive shared text. */
export function SwRegister() {
  useEffect(() => {
    if (process.env.NODE_ENV !== "production" || !("serviceWorker" in navigator)) return;
    navigator.serviceWorker.register("/sw.js").catch(() => {
      // installability is a bonus; the app works the same without it
    });
  }, []);
  return null;
}
