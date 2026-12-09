"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useState } from "react";
import { Menu, X } from "lucide-react";
import { cn } from "@/lib/utils";
import { useBuild } from "@/components/build-provider";

const links = [
  { href: "/#finder", label: "Performance planner" },
  { href: "/catalog", label: "Parts catalog" },
  { href: "/guides", label: "Build guides" },
  { href: "/workshops", label: "Workshops" },
  { href: "/#contact", label: "Contact" },
];

export function SiteHeader() {
  const pathname = usePathname();
  const [open, setOpen] = useState(false);
  const { selected } = useBuild();

  return (
    <header className="sticky top-0 z-50 border-b border-border/80 bg-ink/95 backdrop-blur-md">
      <div className="mx-auto flex h-[74px] max-w-6xl items-center justify-between gap-4 px-4 sm:px-6">
        <Link href="/" className="group flex items-center gap-2" onClick={() => setOpen(false)}>
          <span className="font-display text-xl leading-none text-lime transition-transform group-hover:translate-x-0.5">
            //
          </span>
          <span className="font-display text-[1.05rem] leading-none tracking-tight text-white sm:text-lg">
            ShopTheBuild
          </span>
        </Link>

        <nav className="hidden items-center gap-1 lg:flex">
          {links.map((link) => {
            const active =
              link.href.startsWith("/catalog") && pathname.startsWith("/catalog")
                ? true
                : link.href.startsWith("/guides") && pathname.startsWith("/guides")
                  ? true
                  : link.href.startsWith("/workshops") && pathname.startsWith("/workshops");
            return (
              <Link
                key={link.href}
                href={link.href}
                className={cn(
                  "rounded-sm px-2.5 py-1.5 text-[0.72rem] font-bold uppercase tracking-[0.08em] text-silver transition-colors hover:text-lime",
                  active && "text-lime"
                )}
              >
                {link.label}
              </Link>
            );
          })}
          {selected.length > 0 && (
            <Link
              href="/garage"
              className="ml-2 rounded-sm border border-lime/40 bg-lime/10 px-2.5 py-1.5 text-[0.72rem] font-bold uppercase tracking-[0.08em] text-lime"
            >
              Garage · {selected.length}
            </Link>
          )}
        </nav>

        <button
          type="button"
          className="inline-flex size-10 items-center justify-center rounded-sm border border-border text-silver lg:hidden"
          aria-label={open ? "Close menu" : "Open menu"}
          onClick={() => setOpen((v) => !v)}
        >
          {open ? <X className="size-5" /> : <Menu className="size-5" />}
        </button>
      </div>

      {open && (
        <div className="border-t border-border bg-ink px-4 py-4 lg:hidden">
          <div className="flex flex-col gap-1">
            {links.map((link) => (
              <Link
                key={link.href}
                href={link.href}
                className="rounded-sm px-3 py-3 text-sm font-bold uppercase tracking-[0.08em] text-silver hover:bg-panel hover:text-lime"
                onClick={() => setOpen(false)}
              >
                {link.label}
              </Link>
            ))}
            <Link
              href="/garage"
              className="rounded-sm px-3 py-3 text-sm font-bold uppercase tracking-[0.08em] text-lime"
              onClick={() => setOpen(false)}
            >
              Garage · {selected.length}
            </Link>
          </div>
        </div>
      )}
    </header>
  );
}
