// Validation for the Hauler Vehicle form. Same rules as the backend (operators/vehicle_views.py).
export const LIMITS = { plate_number: 9, vehicle_type: 100 };

// Edit this list to match your vehicle types
export const VEHICLE_TYPES = [
  "Compactor Truck",
  "Dump Truck",
  "Mini Dump Truck",
  "Open Truck",
  "Closed Van",
  "Others",
];

const PLATE_RE = /^([A-Za-z]{2,3})[\s-]?(\d{3,4})$/; // ABC 1234, ABC-123, AB1234
const CAPACITY_MAX = 1000;

// "abc1234" -> "ABC 1234"
export function normalizePlate(v) {
  const m = v.trim().match(PLATE_RE);
  return m ? `${m[1].toUpperCase()} ${m[2]}` : v.trim().toUpperCase();
}

export const validators = {
  hauler_id: (v) => (v ? "" : "Select a hauler."),

  plate_number: (v) => {
    const t = v.trim();
    if (!t) return "Plate number is required.";
    if (!PLATE_RE.test(t)) return "Use a valid plate number, for example ABC 1234.";
    return "";
  },

  vehicle_type: (v) => (v ? "" : "Vehicle type is required."),

  capacity_mt: (v) => {
    const t = String(v).trim();
    if (!t) return "Capacity is required.";
    const n = Number(t);
    if (!Number.isFinite(n) || n <= 0) return "Enter a capacity greater than 0, e.g. 8.5.";
    if (n > CAPACITY_MAX) return `Capacity must be ${CAPACITY_MAX} MT or less.`;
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
    plate_number: normalizePlate(values.plate_number),
    vehicle_type: values.vehicle_type,
    capacity_mt: String(values.capacity_mt).trim(),
  };
}

// Vehicle ID shown on the form, for example VEH-2026-001
export const formatVehicleCode = (id, year) => `VEH-${year}-${String(id).padStart(3, "0")}`;