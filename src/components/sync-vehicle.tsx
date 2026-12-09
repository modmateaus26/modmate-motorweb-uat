"use client";

import { useEffect } from "react";
import { useBuild } from "@/components/build-provider";

export function SyncVehicle({ vehicleId }: { vehicleId: string }) {
  const { setVehicleId, vehicleId: current } = useBuild();

  useEffect(() => {
    if (current !== vehicleId) setVehicleId(vehicleId);
  }, [vehicleId, current, setVehicleId]);

  return null;
}
