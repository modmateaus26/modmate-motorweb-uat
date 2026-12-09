import type { Part, Vehicle } from "@/lib/types";
import { oemTemplates } from "@/lib/data/oem-templates";

function slugify(value: string) {
  return value
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/(^-|-$)/g, "");
}

function vehiclePrefix(vehicle: Vehicle) {
  return vehicle.id
    .split("-")
    .map((part) => part[0])
    .join("")
    .toUpperCase()
    .slice(0, 4);
}

/** Skip forced-induction OEM parts on naturally aspirated platforms. */
function appliesToVehicle(templateKey: string, vehicle: Vehicle) {
  const turboKeys = new Set(["intercooler-oem", "turbo-oem", "wastegate-actuator"]);
  const isNa = !/turbo|diesel/i.test(vehicle.engine);
  if (isNa && turboKeys.has(templateKey)) return false;

  const dieselSkip = new Set(["spark-plugs", "ignition-coils", "high-pressure-pump"]);
  // Keep HPFP for diesels/DI; spark plugs only for petrol
  if (/diesel/i.test(vehicle.engine) && templateKey === "spark-plugs") return false;
  if (/diesel/i.test(vehicle.engine) && templateKey === "ignition-coils") return false;
  if (!/turbo|gdi|di|diesel|coyote|ls3|k20|fa20|cyfb/i.test(`${vehicle.engine} ${vehicle.engineCode}`) &&
      templateKey === "high-pressure-pump" &&
      !/turbo|DI|GDI/i.test(vehicle.engineCode)) {
    // Still include HPFP for modern DI engines - most of our petrol turbos and Coyote/LS may vary
    // Coyote and LS3 are port/DI mix - include for turbos mainly
    if (/LS3|Coyote/i.test(vehicle.engineCode) && dieselSkip.has(templateKey) === false) {
      if (templateKey === "high-pressure-pump") return /DI|GDI/i.test(vehicle.engineCode);
    }
  }

  // Manual clutch kit less relevant messaging for auto-heavy platforms — still show as OEM option
  void dieselSkip;
  return true;
}

export function generateOemParts(vehicles: Vehicle[]): Part[] {
  const parts: Part[] = [];

  for (const vehicle of vehicles) {
    const prefix = vehiclePrefix(vehicle);
    for (const template of oemTemplates) {
      if (!appliesToVehicle(template.key, vehicle)) continue;

      const oemNumber = `${prefix}-${template.numberCode}-${vehicle.yearFrom}`;
      const id = `oem-${vehicle.id}-${template.key}`;
      const slug = slugify(`${vehicle.slug}-${template.key}-oem`);

      parts.push({
        id,
        slug,
        name: template.name,
        brand: vehicle.oemBrand,
        kind: "oem",
        category: template.category,
        stage: "OEM",
        summary: `${template.summary} Listed for ${vehicle.make} ${vehicle.model} ${vehicle.generation} (${vehicle.years}, ${vehicle.engineCode}).`,
        typicalEffect: template.typicalEffect,
        gainHpMin: 0,
        gainHpMax: 0,
        partsPriceMin: template.partsPriceMin,
        partsPriceMax: template.partsPriceMax,
        fittedPriceMin: template.fittedPriceMin,
        fittedPriceMax: template.fittedPriceMax,
        vehicleIds: [vehicle.id],
        fitmentNote: `OEM catalogue entry for ${vehicle.make} ${vehicle.model} ${vehicle.generation}. Confirm VIN and build date before ordering — synthetic part number for demo.`,
        checkedFitment: true,
        imageTone: template.imageTone,
        specs: [...template.specs, "OEM", vehicle.engineCode],
        installOrder: template.installOrder,
        searchQuery: `${vehicle.make} ${vehicle.model} ${template.name} ${oemNumber}`,
        oemNumber,
        system: template.system,
      });
    }
  }

  return parts;
}
