export type BodyStyle =
  | "Sedan"
  | "Hatchback"
  | "Wagon"
  | "Coupe"
  | "Convertible"
  | "Ute"
  | "Dual-cab ute"
  | "SUV / 4WD"
  | "Van";

export type Stage = "OEM" | "Stage 1" | "Stage 2" | "Supporting";

export type PartKind = "oem" | "upgrade";

export type PartCategory =
  | "Engine"
  | "Filters & service"
  | "Cooling"
  | "Fuel"
  | "Intake"
  | "Exhaust"
  | "Ignition & electrics"
  | "Sensors"
  | "Transmission"
  | "Clutch"
  | "Driveline"
  | "Brakes"
  | "Suspension"
  | "Steering"
  | "Wheels & tyres"
  | "Body & exterior"
  | "Interior"
  | "HVAC"
  | "Lighting"
  | "Forced induction"
  | "Tuning"
  | "Chassis"
  | "Engine internals"
  | "Other";

export type Vehicle = {
  id: string;
  slug: string;
  make: string;
  model: string;
  generation: string;
  years: string;
  yearFrom: number;
  yearTo: number;
  engine: string;
  engineCode: string;
  body: BodyStyle;
  factoryKw: number;
  factoryHp: number;
  sensibleFirstStep: string;
  earlyPotentialPct: string;
  advice: string;
  featured?: boolean;
  oemBrand: string;
};

export type Part = {
  id: string;
  slug: string;
  name: string;
  brand: string;
  kind: PartKind;
  category: PartCategory;
  stage: Stage;
  summary: string;
  typicalEffect: string;
  gainHpMin: number;
  gainHpMax: number;
  partsPriceMin: number;
  partsPriceMax: number;
  fittedPriceMin: number;
  fittedPriceMax: number;
  vehicleIds: string[];
  fitmentNote: string;
  checkedFitment: boolean;
  imageTone: string;
  specs: string[];
  installOrder: number;
  searchQuery: string;
  oemNumber?: string;
  system: string;
};

export type Guide = {
  id: string;
  slug: string;
  title: string;
  subtitle: string;
  vehicleLabel: string;
  years: string;
  summary: string;
  sections: { heading: string; body: string }[];
};

export type Workshop = {
  id: string;
  name: string;
  suburb: string;
  state: string;
  specialty: string;
  plan: "Basic" | "Featured" | "Premium";
  blurb: string;
  phone?: string;
  website?: string;
};

export type PlateLookupResult = {
  plate: string;
  state: string;
  description: string;
  vehicleId: string;
};
