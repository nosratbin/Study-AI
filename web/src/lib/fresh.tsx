"use client";

import { useRouter } from "next/navigation";
import type { ComponentType } from "react";

/**
 * Starts a page over each time a link or redirect opens it. Next keeps a page you leave alive, state and all, so without
 * this a finished form or test is still finished on the next visit. Back and Forward still restore it as it was.
 */
export function fresh(Page: ComponentType) {
  return function FreshPage() {
    return <Page key={useRouter().bfcacheId} />;
  };
}
