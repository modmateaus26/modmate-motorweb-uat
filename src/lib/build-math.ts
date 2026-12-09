import { midpoint } from "@/lib/data/parts";
import type { Part } from "@/lib/types";

export function estimateBuild(selected: Part[]) {
  const partsEstimate = selected.reduce(
    (sum, p) => sum + midpoint(p.partsPriceMin, p.partsPriceMax),
    0
  );
  const fittedEstimate = selected.reduce(
    (sum, p) => sum + midpoint(p.fittedPriceMin, p.fittedPriceMax),
    0
  );

  const powerParts = selected.filter((p) => p.gainHpMax > 0);
  const strongest = powerParts.sort((a, b) => b.gainHpMax - a.gainHpMax)[0];

  return {
    partsEstimate,
    fittedEstimate,
    count: selected.length,
    gainLabel: strongest
      ? `+${strongest.gainHpMin}–${strongest.gainHpMax} hp (strongest power part)`
      : "Start selecting",
    installOrder: [...selected].sort(
      (a, b) => a.installOrder - b.installOrder || a.name.localeCompare(b.name)
    ),
  };
}
