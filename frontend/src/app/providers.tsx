"use client";

import { AuthProvider } from "@/components/auth-provider";

/** Wrap the application in its client-side context providers. */
export function Providers({ children }: Readonly<{ children: React.ReactNode }>) {
  return <AuthProvider>{children}</AuthProvider>;
}
