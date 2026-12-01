    // Validation for the Hauler Profile form. Same rules as the backend (operators/hauler_views.py).
export const LIMITS = {
  name_of_operator: 255,
  address: 500,
  email_add: 150,
  contact: 30,
  geotag: 100,
  ceo_owner_pres: 150,
  pco_authorized_person: 150,
};

const EMAIL_RE = /^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$/;
const GEO_RE = /^\s*(-?\d{1,2}(?:\.\d+)?)\s*,\s*(-?\d{1,3}(?:\.\d+)?)\s*$/;

const required = (label, v, max) => {
  if (!v.trim()) return `${label} is required.`;
  if (v.trim().length > max) return `${label} must be ${max} characters or less.`;
  return "";
};

export const validators = {
  name_of_operator: (v) => required("Name of operator", v, LIMITS.name_of_operator),

  date_established: (v) => {
    if (!v) return "Date established is required.";
    const d = new Date(`${v}T00:00:00`);
    if (Number.isNaN(d.getTime()) || v < "1900-01-01") return "Enter a valid date.";
    if (d > new Date()) return "Date established cannot be in the future.";
    return "";
  },

  address: (v) => required("Address", v, LIMITS.address),

  email_add: (v) => {
    const t = v.trim();
    if (!t) return "Email address is required.";
    if (!EMAIL_RE.test(t)) return "Enter a valid email, for example hauler@logistics.com.";
    if (t.length > LIMITS.email_add) return `Email must be ${LIMITS.email_add} characters or less.`;
    return "";
  },

  contact: (v) => {
    const t = v.trim();
    if (!t) return "Contact number is required.";
    const digits = t.replace(/\D/g, "");
    if (!/^[0-9+()\-\s]+$/.test(t) || digits.length < 7 || digits.length > 13 || t.length > LIMITS.contact)
      return "Enter a valid mobile or landline number, e.g. 09181234567.";
    return "";
  },

  geotag: (v) => {
    if (!v.trim()) return "Geotag coordinates are required.";
    const m = v.match(GEO_RE);
    if (!m) return "Use latitude, longitude, for example 10.3201, 123.8912.";
    if (Math.abs(+m[1]) > 90) return "Latitude must be between -90 and 90.";
    if (Math.abs(+m[2]) > 180) return "Longitude must be between -180 and 180.";
    return "";
  },

  ceo_owner_pres: (v) => required("CEO / Owner / President", v, LIMITS.ceo_owner_pres),

  pco_authorized_person: (v) => required("PCO / Authorized Person", v, LIMITS.pco_authorized_person),
};

export function validateAll(values) {
  const errors = {};
  for (const key of Object.keys(validators)) {
    const msg = validators[key](values[key] ?? "");
    if (msg) errors[key] = msg;
  }
  return errors;
}

// Turns the form values into the JSON the backend expects.
export function buildPayload(values) {
  const g = values.geotag.match(GEO_RE);
  return {
    name_of_operator: values.name_of_operator.trim(),
    date_established: values.date_established,
    address: values.address.trim(),
    email_add: values.email_add.trim().toLowerCase(),
    contact: values.contact.trim(),
    geotag: `${g[1]}, ${g[2]}`,
    ceo_owner_pres: values.ceo_owner_pres.trim(),
    pco_authorized_person: values.pco_authorized_person.trim(),
  };
}

// Operator ID shown on the form, for example HLR-2026-003
export const formatHaulerCode = (id, year) => `HLR-${year}-${String(id).padStart(3, "0")}`;