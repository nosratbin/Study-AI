"use client";

import { useRouter } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import { BookOpen, FileText, Trophy, X, type LucideIcon } from "lucide-react";
import { Command, CommandGroup, CommandInput, CommandItem, CommandList } from "@/components/vengeance/command";
import { Dialog, DialogClose, DialogContent, DialogDescription, DialogTitle } from "@/components/vengeance/dialog";
import { api } from "@/lib/api";
import type { SearchHit } from "@/lib/types";

interface Page {
  href: string;
  label: string;
  icon: LucideIcon;
}

const KINDS: Record<SearchHit["kind"], { heading: string; icon: LucideIcon; href: (ref: string) => string }> = {
  course: { heading: "Courses", icon: BookOpen, href: (r) => `/learn/${encodeURIComponent(r)}` },
  lesson: { heading: "Lessons", icon: FileText, href: (r) => `/lessons/${encodeURIComponent(r)}` },
  opportunity: { heading: "Opportunities", icon: Trophy, href: (r) => `/opportunities-hub/${encodeURIComponent(r)}` },
};

/** Jump to any page, course, lesson or opportunity. Opens with Ctrl+K / Cmd+K or the search buttons in the app shell. */
export function QuickSearch({ open, onOpenChange, pages }: { open: boolean; onOpenChange: (open: boolean) => void; pages: Page[] }) {
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key.toLowerCase() !== "k" || !(e.ctrlKey || e.metaKey) || e.shiftKey || e.altKey) return;
      e.preventDefault();
      onOpenChange(!open);
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open, onOpenChange]);

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      {/* Pinned near the top, so the list doesn't jump as it grows and a phone's keyboard doesn't cover it. */}
      <DialogContent className="top-4 translate-y-0 gap-0 overflow-hidden bg-card p-0 sm:top-[12vh]">
        <DialogTitle className="sr-only">Search</DialogTitle>
        <DialogDescription className="sr-only">Find a page, course, lesson or opportunity.</DialogDescription>
        <Palette pages={pages} close={() => onOpenChange(false)} />
      </DialogContent>
    </Dialog>
  );
}

function Palette({ pages, close }: { pages: Page[]; close: () => void }) {
  const router = useRouter();
  const [text, setText] = useState("");
  const [found, setFound] = useState<{ q: string; hits: SearchHit[]; failed?: boolean }>({ q: "", hits: [] });
  const q = text.trim().replace(/\s+/g, " ");
  const searchable = q.replace(/ /g, "").length >= 2;

  useEffect(() => {
    if (!searchable) return;
    let live = true;
    const t = setTimeout(() => {
      api<SearchHit[]>(`/search?q=${encodeURIComponent(q)}`).then(
        (hits) => live && setFound({ q, hits }),
        () => live && setFound({ q, hits: [], failed: true }),
      );
    }, 250);
    return () => {
      live = false;
      clearTimeout(t);
    };
  }, [q, searchable]);

  // cmdk loses its selection when several rows go at once, and Enter then does nothing. Its own Home key picks the
  // first row again and tells screen readers.
  const root = useRef<HTMLDivElement>(null);
  useEffect(() => {
    root.current?.dispatchEvent(new KeyboardEvent("keydown", { key: "Home", bubbles: true }));
  }, [found]);

  const words = q.toLowerCase().split(" ");
  const matching = pages.filter((p) => words.every((w) => p.label.toLowerCase().includes(w)));
  const hits = searchable ? found.hits : [];
  const settled = !searchable || found.q === q;
  const go = (href: string) => {
    close();
    router.push(href);
  };

  return (
    <Command ref={root} shouldFilter={false} label="Search" className="bg-card">
      <div className="relative **:data-[slot=command-input-wrapper]:h-12 **:data-[slot=command-input-wrapper]:border-b-2 has-[input:focus-visible]:**:data-[slot=command-input-wrapper]:border-brand-500">
        {/* 16px on phones: iOS zooms the page into smaller inputs. The dialog would cut the focus ring off, so the line below shows the focus. */}
        <CommandInput value={text} onValueChange={setText} maxLength={80} placeholder="Search pages, courses, lessons…" className="h-12 pr-10 text-base outline-none! sm:text-sm" />
        <DialogClose className="absolute right-2 top-1/2 grid size-9 -translate-y-1/2 place-items-center rounded-lg text-muted hover:bg-surface hover:text-ink" aria-label="Close search">
          <X className="size-4" aria-hidden />
        </DialogClose>
      </div>
      <CommandList className="max-h-[min(24rem,55dvh)]">
        {matching.length > 0 && (
          <CommandGroup heading="Pages">
            {matching.map(({ href, label, icon: Icon }) => (
              <CommandItem key={href} value={href} onSelect={() => go(href)} className="min-h-10 rounded-lg">
                <Icon aria-hidden /> {label}
              </CommandItem>
            ))}
          </CommandGroup>
        )}
        {/* Groups follow the order of the hits: the server puts the best match first. */}
        {[...new Set(hits.map((h) => h.kind))].map((kind) => {
          const rows = hits.filter((h) => h.kind === kind);
          const { heading, icon: Icon, href } = KINDS[kind];
          return (
            <CommandGroup key={kind} heading={heading}>
              {rows.map((h) => (
                <CommandItem key={h.ref} value={href(h.ref)} onSelect={() => go(href(h.ref))} className="min-h-10 rounded-lg">
                  <Icon aria-hidden />
                  <span className="min-w-0">
                    <span className="block truncate">{h.title}</span>
                    <span className="block truncate text-xs text-muted">{h.note}</span>
                  </span>
                </CommandItem>
              ))}
            </CommandGroup>
          );
        })}
      </CommandList>
      <p role="status" className="px-4 text-center text-sm text-muted not-empty:py-3">
        {!settled ? (matching.length + hits.length ? "" : "Searching…")
          : found.failed && searchable ? "Search isn't working right now. You can still open the pages above."
          : matching.length + hits.length === 0 ? `Nothing found for “${q}”.` : ""}
      </p>
    </Command>
  );
}
