"use client";

import Image from "next/image";
import { useState } from "react";

/** Show a site's icon, falling back to a local globe when it is unavailable. */
export function SiteIcon({ url }: { url: string }) {
  const [attempt, setAttempt] = useState(0);
  let origin: string;
  try {
    origin = new URL(url).origin;
  } catch {
    origin = "";
  }
  const sources = origin ? [`${origin}/favicon.png`, `${origin}/favicon.ico`] : [];
  const source = sources[attempt];

  return <span aria-hidden="true" className="grid size-10 shrink-0 place-items-center rounded-lg bg-slate-100">
    {source ? <Image alt="" className="size-6 object-contain" height={24} onError={() => setAttempt((current) => current + 1)} referrerPolicy="no-referrer" src={source} unoptimized width={24} /> : <Image alt="" className="size-6 opacity-60" height={24} src="/globe.svg" width={24} />}
  </span>;
}
