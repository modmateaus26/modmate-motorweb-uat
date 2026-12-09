import {
  formatAud,
  getPartsForVehicle,
  midpoint,
} from "@/lib/data/parts";
import { getVehicleById, vehicles } from "@/lib/data/vehicles";
import type { Part, Vehicle } from "@/lib/types";

export type ChatMessage = {
  role: "user" | "assistant" | "system";
  content: string;
};

function detectVehicle(text: string): Vehicle | undefined {
  const lower = text.toLowerCase();
  return vehicles.find((v) => {
    const tokens = [
      v.slug.replace(/-/g, " "),
      `${v.make} ${v.model}`,
      v.generation,
      v.engineCode.toLowerCase(),
    ];
    return tokens.some((t) => lower.includes(t.toLowerCase()));
  });
}

function budgetFromText(text: string): number | null {
  // Prefer explicit money forms so "Stage 1" does not win over "$5k" / "under 5000".
  const patterns = [
    /(?:\$|aud\s*)\s*(\d{1,3}(?:,\d{3})*|\d+(?:\.\d+)?)\s*(k)?/i,
    /(?:budget|under|below|max|up to)\s*(?:of\s*)?(?:\$|aud\s*)?\s*(\d{1,3}(?:,\d{3})*|\d+(?:\.\d+)?)\s*(k)?/i,
    /(\d{1,3}(?:,\d{3})+|\d{4,})\s*(k)?/i,
  ];
  for (const pattern of patterns) {
    const match = text.match(pattern);
    if (!match) continue;
    let n = Number(match[1].replace(/,/g, ""));
    if (Number.isNaN(n)) continue;
    if (match[2]) n *= 1000;
    if (n < 500) continue;
    return Math.round(n);
  }
  return null;
}

function summarizeParts(list: Part[], limit = 6) {
  return list
    .slice(0, limit)
    .map(
      (p) =>
        `• ${p.name} (${p.kind === "oem" ? "OEM" : p.stage}) — parts ${formatAud(p.partsPriceMin)}–${formatAud(p.partsPriceMax)}${p.oemNumber ? ` · ${p.oemNumber}` : ""}`
    )
    .join("\n");
}

export function buildAdvisorContext(vehicleId?: string | null) {
  const vehicle = vehicleId ? getVehicleById(vehicleId) : undefined;
  const oem = vehicle ? getPartsForVehicle(vehicle.id, "oem") : [];
  const upgrades = vehicle ? getPartsForVehicle(vehicle.id, "upgrade") : [];
  return {
    vehicle,
    oemCount: oem.length,
    upgradeCount: upgrades.length,
    oemSample: oem.slice(0, 12),
    upgradeSample: upgrades.slice(0, 12),
    systems: [...new Set(oem.map((p) => p.system))],
  };
}

export function localBuildAdvisor(opts: {
  messages: ChatMessage[];
  vehicleId?: string | null;
}): { reply: string; mode: "local" } {
  const lastUser = [...opts.messages].reverse().find((m) => m.role === "user");
  const text = lastUser?.content?.trim() || "";
  const lower = text.toLowerCase();

  let vehicle =
    (opts.vehicleId ? getVehicleById(opts.vehicleId) : undefined) ||
    detectVehicle(text);

  if (!vehicle && /(hi|hello|hey|help|advice|build)/i.test(lower) && text.length < 40) {
    return {
      mode: "local",
      reply: [
        "G'day — I'm the ShopTheBuild project advisor.",
        "",
        "Tell me your car (make / model / generation) and what you want from the build: daily, tow, mountain roads, track days, or a full custom project.",
        "",
        `I can advise across ${vehicles.length} platforms with full OEM system catalogues plus performance upgrades.`,
        "Examples: Honda Civic Type R FK8, Audi S3 8V, Holden VF SS, Toyota Hilux GUN126, Subaru WRX VA, Ford Mustang GT S550.",
      ].join("\n"),
    };
  }

  if (!vehicle) {
    return {
      mode: "local",
      reply: [
        "I couldn't match a vehicle yet.",
        "",
        "Name the make, model and generation (e.g. “Holden VF SS” or “FK8 Type R”), or pick your car in the planner first so chat stays locked to that build.",
        "",
        "Available platforms right now:",
        ...vehicles.map((v) => `• ${v.make} ${v.model} ${v.generation} (${v.years})`),
      ].join("\n"),
    };
  }

  const oem = getPartsForVehicle(vehicle.id, "oem");
  const upgrades = getPartsForVehicle(vehicle.id, "upgrade");
  const budget = budgetFromText(text);
  const wantsOem =
    /oem|genuine|stock|service|dealer|replace|repair|maintenance|broken|worn/i.test(lower);
  const wantsPower =
    /power|hp|kw|tune|boost|stage|fast|dyno|exhaust|intake|turbo/i.test(lower);
  const wantsBrake = /brake|stop|pads|rotors/i.test(lower);
  const wantsSusp = /suspension|coilover|handling|corner/i.test(lower);
  const wantsCustom = /custom|project|build plan|full build|advise|advice|recommend/i.test(lower);

  const lines: string[] = [];
  lines.push(
    `**${vehicle.make} ${vehicle.model} ${vehicle.generation}** · ${vehicle.years} · ${vehicle.engine} (${vehicle.engineCode})`
  );
  lines.push(
    `Factory baseline: **${vehicle.factoryKw} kW / ${vehicle.factoryHp} hp**. Sensible first step: ${vehicle.sensibleFirstStep}.`
  );
  lines.push("");
  lines.push(vehicle.advice);
  lines.push("");
  lines.push(
    `Catalogue for this car: **${oem.length} OEM parts** across ${[...new Set(oem.map((p) => p.system))].length} systems, plus **${upgrades.length} upgrade options**.`
  );

  if (wantsOem || (!wantsPower && !wantsCustom && /filter|pad|sensor|gasket|hose|radiator|battery/i.test(lower))) {
    const hit = oem.filter((p) =>
      lower
        .split(/\W+/)
        .filter((w) => w.length > 3)
        .some((w) => `${p.name} ${p.system} ${p.category}`.toLowerCase().includes(w))
    );
    const list = hit.length ? hit : oem.slice(0, 8);
    lines.push("");
    lines.push("**OEM parts to consider**");
    lines.push(summarizeParts(list, 8));
  }

  if (wantsBrake) {
    const brakes = [...upgrades, ...oem].filter((p) => p.category === "Brakes");
    lines.push("");
    lines.push("**Brakes path**");
    lines.push(
      "Fit grippy pads/fluid (or OEM pads if you're refreshing stock) before asking for more power. Then consider a big-brake kit if you track the car."
    );
    lines.push(summarizeParts(brakes, 6));
  }

  if (wantsSusp) {
    const susp = [...upgrades, ...oem].filter((p) =>
      ["Suspension", "Steering", "Wheels & tyres"].includes(p.category)
    );
    lines.push("");
    lines.push("**Handling path**");
    lines.push("Tyres first, then dampers/springs or coilovers, then alignment. OEM arms/bushes matter if mileage is high.");
    lines.push(summarizeParts(susp, 6));
  }

  if (wantsPower || wantsCustom || (!wantsOem && !wantsBrake && !wantsSusp)) {
    const staged = [...upgrades].sort((a, b) => a.installOrder - b.installOrder);
    const withinBudget = budget
      ? staged.filter((p) => midpoint(p.fittedPriceMin, p.fittedPriceMax) <= budget!)
      : staged;

    lines.push("");
    lines.push("**Custom project build order**");
    lines.push(
      "1. Health check / service (OEM filters, fluids, plugs, scans)\n2. Tyres & brakes\n3. Cooling & fuel support\n4. Intake / exhaust\n5. Calibration\n6. Bigger hardware only after the above is solid"
    );
    lines.push("");
    lines.push(
      budget
        ? `Inside about **${formatAud(budget)}** fitted midpoints, I'd prioritise:`
        : "Recommended upgrade sequence for this platform:"
    );
    lines.push(summarizeParts(withinBudget.length ? withinBudget : staged, 7));

    const strongest = staged.filter((p) => p.gainHpMax > 0).sort((a, b) => b.gainHpMax - a.gainHpMax)[0];
    if (strongest) {
      lines.push("");
      lines.push(
        `Indicative peak power part: **${strongest.name}** (+${strongest.gainHpMin}–${strongest.gainHpMax} hp). Don't add every advertised gain together.`
      );
    }
  }

  lines.push("");
  lines.push(
    "Confirm VIN, engine code and road-use rules for your state before ordering. I can refine this — tell me budget, use case (daily / tow / track), and whether you want OEM refreshes, Stage 1, or a full custom project."
  );

  return { mode: "local", reply: lines.join("\n") };
}

export function systemPromptForLlm(vehicleId?: string | null) {
  const ctx = buildAdvisorContext(vehicleId);
  const vehicleLine = ctx.vehicle
    ? `Active vehicle: ${ctx.vehicle.make} ${ctx.vehicle.model} ${ctx.vehicle.generation} (${ctx.vehicle.years}), engine ${ctx.vehicle.engine} / ${ctx.vehicle.engineCode}, factory ${ctx.vehicle.factoryKw} kW. OEM parts available: ${ctx.oemCount}. Upgrades: ${ctx.upgradeCount}. Systems: ${ctx.systems.join(", ")}.`
    : "No vehicle selected yet — ask for make/model/generation.";

  return [
    "You are the ShopTheBuild live project advisor for Australian drivers.",
    "Help customers plan custom project vehicle builds using OEM parts and performance upgrades.",
    "Be practical, concise, and safety-first. Use AUD. Never invent illegal modifications as road-legal.",
    "Gains from multiple parts must not be summed. Prefer install order: health → tyres/brakes → cooling/fuel → intake/exhaust → tune → big hardware.",
    "When recommending parts, prefer items that exist in the ShopTheBuild catalogue context below.",
    vehicleLine,
    ctx.upgradeSample.length
      ? `Upgrade samples:\n${summarizeParts(ctx.upgradeSample, 10)}`
      : "",
    ctx.oemSample.length ? `OEM samples:\n${summarizeParts(ctx.oemSample, 10)}` : "",
  ]
    .filter(Boolean)
    .join("\n\n");
}
