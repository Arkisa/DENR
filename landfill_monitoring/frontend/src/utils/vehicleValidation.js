// Validation for the Hauler Vehicle form. Same rules as the backend (operators/vehicle_views.py).
export const LIMITS = { plate_number: 20, vehicle_type: 100 };

export const VEHICLE_TYPES = [
  "Compactor Truck",
  "Dump Truck",
  "Open Truck",
  "Closed Van",
  "Flatbed Truck",
  "Others",
];

const PLATE_RE = /^[A-Z0-9][A-Z0-9 -]{2,19}$/;
const cleanPlate = (v) => v.trim().toUpperCase().replace(/\s+/g, " ");

export const validators = {
  hauler_id: (v) => (v ? "" : "Select a hauler."),

  plate_number: (v) => {
    const t = cleanPlate(v);
    if (!t) return "Plate number is required.";
    if (!PLATE_RE.test(t)) return "Enter a valid plate number, e.g. ABC 1234.";
    return "";
  },

  vehicle_type: (v) => (v ? "" : "Vehicle type is required."),

  capacity_mt: (v) => {
    const t = String(v).trim();
    if (!t) return "Capacity is required.";
    const n = Number(t);
    if (!Number.isFinite(n) || n <= 0) return "Enter a capacity greater than 0, e.g. 8.5.";
    if (n > 1000) return "Capacity must be 1000 MT or less.";
    return "";
  },
};

export function validateAll(values) {
  const errors = {};
  for (const key of Object.keys(validators)) {
    const msg = validators[key](values[key] ?? "");
    if (msg) errors[key] = msg;
  }
  return errors;
}

export function buildPayload(values) {
  return {
    hauler_id: values.hauler_id,
    plate_number: cleanPlate(values.plate_number),
    vehicle_type: values.vehicle_type,
    capacity_mt: String(values.capacity_mt).trim(),
  };
}

// Vehicle ID shown on the form, for example VEH-2026-001
export const formatVehicleCode = (id, year) => `VEH-${year}-${String(id).padStart(3, "0")}`;