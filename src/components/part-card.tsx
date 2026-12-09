"use client";

import Link from "next/link";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { useBuild } from "@/components/build-provider";
import { formatAud } from "@/lib/data/parts";
import type { Part } from "@/lib/types";
import { cn } from "@/lib/utils";

type Props = {
  part: Part;
  compact?: boolean;
};

export function PartCard({ part, compact = false }: Props) {
  const { togglePart, isSelected } = useBuild();
  const selected = isSelected(part.id);
  const searchUrl = `https://www.google.com/search?q=${encodeURIComponent(part.searchQuery + " Australia buy")}`;
  const installerUrl = `https://www.google.com/maps/search/${encodeURIComponent(
    (part.kind === "oem" ? "dealer parts" : part.category) + " workshop near me"
  )}`;

  return (
    <article
      className={cn(
        "flex flex-col overflow-hidden rounded-[3px] border bg-white text-ink shadow-sm transition-shadow hover:shadow-md",
        part.kind === "oem" ? "border-ink/15" : "border-lime/35",
        selected && "ring-2 ring-lime"
      )}
    >
      <div
        className="relative h-24 w-full"
        style={{
          background: `linear-gradient(135deg, ${part.imageTone} 0%, #0b0b0c 100%)`,
        }}
      >
        <div className="absolute inset-0 opacity-30 [background-image:repeating-linear-gradient(90deg,transparent,transparent_11px,rgba(255,255,255,.08)_12px)]" />
        <div className="absolute bottom-3 left-3 right-3 flex items-end justify-between gap-2">
          <p className="font-display text-base leading-none text-white drop-shadow">
            {part.brand}
          </p>
          <span className="rounded-[3px] bg-ink/70 px-2 py-1 text-[0.65rem] font-bold uppercase tracking-[0.08em] text-silver">
            {part.kind === "oem" ? part.system : `Order ${part.installOrder}`}
          </span>
        </div>
      </div>

      <div className="flex flex-1 flex-col p-4">
        <div className="flex flex-wrap gap-1.5">
          <Badge
            className={cn(
              "rounded-[3px] border-0 text-[0.65rem] font-bold uppercase tracking-[0.06em]",
              part.kind === "oem" ? "bg-ink text-silver" : "bg-ink text-lime"
            )}
          >
            {part.kind === "oem" ? "OEM part" : part.stage}
          </Badge>
          {part.kind === "upgrade" && (
            <Badge
              variant="outline"
              className={cn(
                "rounded-[3px] text-[0.65rem] font-bold uppercase tracking-[0.06em]",
                part.checkedFitment
                  ? "border-lime-deep/50 text-lime-deep"
                  : "border-orange/60 text-orange"
              )}
            >
              {part.checkedFitment ? "Maker-listed fitment" : "Generic guide"}
            </Badge>
          )}
          {part.oemNumber && (
            <Badge
              variant="outline"
              className="rounded-[3px] border-ink/20 font-mono text-[0.65rem] text-ink/70"
            >
              {part.oemNumber}
            </Badge>
          )}
        </div>

        <h3 className="mt-3 font-display text-lg leading-tight text-ink">
          <Link href={`/catalog/${part.slug}`} className="hover:text-lime-deep">
            {part.name}
          </Link>
        </h3>
        <p className="mt-1 text-[0.7rem] font-bold uppercase tracking-[0.08em] text-ink/45">
          {part.category}
        </p>
        {!compact && (
          <p className="mt-2 line-clamp-3 text-sm leading-relaxed text-ink/70">{part.summary}</p>
        )}

        <dl className="mt-4 grid grid-cols-2 gap-2 text-sm">
          <div className="rounded-[3px] bg-paper-inset p-2.5">
            <dt className="text-[0.65rem] font-bold uppercase tracking-[0.06em] text-ink/45">
              Typical effect
            </dt>
            <dd className="mt-1 font-semibold text-ink">{part.typicalEffect}</dd>
          </div>
          <div className="rounded-[3px] bg-paper-inset p-2.5">
            <dt className="text-[0.65rem] font-bold uppercase tracking-[0.06em] text-ink/45">
              {part.kind === "oem" ? "Power" : "Estimated gain"}
            </dt>
            <dd className="mt-1 font-semibold text-ink">
              {part.gainHpMax > 0
                ? `+${part.gainHpMin}–${part.gainHpMax} hp`
                : part.kind === "oem"
                  ? "OEM / service"
                  : "No direct HP gain"}
            </dd>
          </div>
          <div className="rounded-[3px] bg-paper-inset p-2.5">
            <dt className="text-[0.65rem] font-bold uppercase tracking-[0.06em] text-ink/45">
              Parts only
            </dt>
            <dd className="mt-1 font-semibold text-ink">
              {formatAud(part.partsPriceMin)}–{formatAud(part.partsPriceMax)}
            </dd>
          </div>
          <div className="rounded-[3px] bg-paper-inset p-2.5">
            <dt className="text-[0.65rem] font-bold uppercase tracking-[0.06em] text-ink/45">
              Typical fitted
            </dt>
            <dd className="mt-1 font-semibold text-ink">
              {formatAud(part.fittedPriceMin)}–{formatAud(part.fittedPriceMax)}
            </dd>
          </div>
        </dl>

        <div className="mt-auto flex flex-col gap-2 pt-4">
          <Button
            type="button"
            onClick={() => togglePart(part.id)}
            className={cn(
              "h-11 w-full rounded-[3px] text-sm font-bold",
              selected
                ? "bg-lime text-ink hover:bg-lime-deep"
                : "bg-ink text-lime hover:bg-ink/90"
            )}
          >
            {selected ? "✓ Added to build" : "+ Add to build"}
          </Button>
          <div className="grid grid-cols-2 gap-2">
            <a
              href={searchUrl}
              target="_blank"
              rel="noreferrer"
              className="inline-flex h-9 items-center justify-center rounded-[3px] bg-ink px-2 text-center text-xs font-bold text-white hover:bg-ink/90"
            >
              {part.kind === "oem" ? "Find OEM stock ↗" : "Live listings ↗"}
            </a>
            <a
              href={installerUrl}
              target="_blank"
              rel="noreferrer"
              className="inline-flex h-9 items-center justify-center rounded-[3px] bg-ink px-2 text-center text-xs font-bold text-white hover:bg-ink/90"
            >
              Find installer ↗
            </a>
          </div>
        </div>
      </div>
    </article>
  );
}
