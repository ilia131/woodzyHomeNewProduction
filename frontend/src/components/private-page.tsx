import type { ReactNode } from "react";
import { PageHeading } from "./shop";

export function PrivatePage({ title, children }: { title: string; children: ReactNode }) {
  return <div className="shell page-space"><PageHeading title={title} />{children}</div>;
}

export function privateMetadata(title: string) {
  return { title, robots: { index: false, follow: false } };
}
