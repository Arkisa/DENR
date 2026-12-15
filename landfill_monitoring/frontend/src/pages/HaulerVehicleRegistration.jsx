import { useEffect, useState } from "react";
import { createHaulerVehicle, getMyHaulers, getNextVehicleId, listVehicles } from "../api.js";
import Field from "../components/Field.jsx";
import { AlertIcon, CheckIcon, CloseIcon, HistoryIcon, TruckPlusIcon } from "../components/Icons.jsx";
import { todayISO } from "../utils/validation.js";
import {
  LIMITS, VEHICLE_TYPES, buildPayload, formatVehicleCode, validateAll, validators,
} from "../utils/vehicleValidation.js";

const EMPTY = { hauler_id: "", plate_number: "", vehicle_type: "", capacity_mt: "" };
const ORDER = ["hauler_id", "plate_number", "vehicle_type", "capacity_mt"];

export default function HaulerVehicleRegistration() {
  const today = todayISO();
  const year = today.slice(0, 4);

  const [values, setValues] = useState(EMPTY);
  const [errors, setErrors] = useState({});
  const [submitting, setSubmitting] = useState(false);
  const [banner, setBanner] = useState(null); // { type: "success" | "error", message }
  const [nextId, setNextId] = useState(null);
  const [haulers, setHaulers] = useState(null); // null = still loading
  const [vehicles, setVehicles] = useState([]);
  const [total, setTotal] = useState(0);
  const [listLoaded, setListLoaded] = useState(false);

  async function refreshList() {
    try {
      const r = await listVehicles();
      setVehicles(r.vehicles || []);
      setTotal(r.total || 0);
    } catch {
      setVehicles([]);
      setTotal(0);
    } finally {
      setListLoaded(true);
    }
  }

  useEffect(() => {
    getNextVehicleId().then(setNextId);
    getMyHaulers().then(setHaulers).catch(() => setHaulers([]));
    refreshList();
  }, []);

  const vehicleCode = nextId ? formatVehicleCode(nextId, year) : "Assigned on save";

  function handleChange(e) {
    const { name, value } = e.target;
    setValues((v) => ({ ...v, [name]: value }));
    if (errors[name]) setErrors((er) => ({ ...er, [name]: validators[name](value) }));
  }

  function handleBlur(e) {
    const { name, value } = e.target;
    if (value === "" && !errors[name]) return; // do not nag on untouched empty fields
    setErrors((er) => ({ ...er, [name]: validators[name](value) }));
  }

  async function handleSubmit(e) {
    e.preventDefault();
    setBanner(null);

    const found = validateAll(values);
    setErrors(found);
    const firstBad = ORDER.find((k) => found[k]);
    if (firstBad) {
      document.getElementById(firstBad)?.focus();
      return;
    }

    setSubmitting(true);
    try {
      const payload = buildPayload(values);
      const res = await createHaulerVehicle(payload);
      const code = formatVehicleCode(res.vehicle_id, year);
      setBanner({ type: "success", message: `Vehicle ${payload.plate_number} (${code}) was registered successfully.` });
      setValues(EMPTY);
      setErrors({});
      setNextId(await getNextVehicleId());
      await refreshList();
      window.scrollTo({ top: 0, behavior: "smooth" });
    } catch (err) {
      if (err.code === "PLATE_EXISTS") {
        setErrors({ plate_number: err.message });
        document.getElementById("plate_number")?.focus();
      } else {
        setBanner({ type: "error", message: err.message });
        window.scrollTo({ top: 0, behavior: "smooth" });
      }
    } finally {
      setSubmitting(false);
    }
  }

  const bind = (name) => ({
    id: name,
    name,
    value: values[name],
    onChange: handleChange,
    onBlur: handleBlur,
    "aria-invalid": errors[name] ? "true" : undefined,
    "aria-describedby": errors[name] ? `${name}-error` : undefined,
  });

  const noHaulers = haulers !== null && haulers.length === 0;

  return (
    <>
      <div className="page-head">
        <h1>Hauler Vehicle Registration</h1>
        <p>Register collection vehicles and link them to accredited haulers</p>
      </div>

      {banner && (
        <div className={`banner banner-${banner.type}`} role={banner.type === "error" ? "alert" : "status"}>
          {banner.type === "success" ? <CheckIcon /> : <AlertIcon />}
          <p>{banner.message}</p>
          <button type="button" className="banner-close" onClick={() => setBanner(null)} aria-label="Dismiss message">
            <CloseIcon />
          </button>
        </div>
      )}

      <form className="card" onSubmit={handleSubmit} noValidate>
        <div className="meta-panel">
          <div>
            <label htmlFor="vehicle_code">Vehicle ID</label>
            <input id="vehicle_code" className="readonly mono" value={vehicleCode} readOnly tabIndex={-1} />
          </div>
          <div>
            <label htmlFor="date_registration">Date of Registration</label>
            <input id="date_registration" className="readonly mono" value={today} readOnly tabIndex={-1} />
          </div>
        </div>

        <div className="grid">
          <Field id="hauler_id" label="Hauler" required full error={errors.hauler_id}>
            <select {...bind("hauler_id")} disabled={!haulers || noHaulers}>
              <option value="">{haulers === null ? "Loading haulers..." : "Select accredited hauler"}</option>
              {(haulers || []).map((h) => (
                <option key={h.operator_id} value={h.operator_id}>
                  {h.operator_id} - {h.name_of_operator}
                </option>
              ))}
            </select>
            {noHaulers && (
              <p className="field-hint">No accredited haulers yet. Register a hauler profile first.</p>
            )}
          </Field>

          <Field id="plate_number" label="Plate Number" required error={errors.plate_number}>
            <input {...bind("plate_number")} className="mono upper" type="text" maxLength={LIMITS.plate_number}
              placeholder="e.g. ABC 1234" autoComplete="off" />
          </Field>

          <Field id="vehicle_type" label="Vehicle Type" required error={errors.vehicle_type}>
            <select {...bind("vehicle_type")}>
              <option value="">Select vehicle type</option>
              {VEHICLE_TYPES.map((t) => <option key={t} value={t}>{t}</option>)}
            </select>
          </Field>

          <Field id="capacity_mt" label="Capacity (MT)" required error={errors.capacity_mt}>
            <input {...bind("capacity_mt")} className="mono" type="text" inputMode="decimal" maxLength={7}
              placeholder="e.g. 8.5" autoComplete="off" />
          </Field>
        </div>

        <div className="actions" style={{ justifyContent: "flex-end" }}>
          <button type="submit" className="btn btn-primary" disabled={submitting || noHaulers}>
            {submitting ? <><span className="spinner" /> Saving</> : <><TruckPlusIcon /> Register Vehicle</>}
          </button>
        </div>
      </form>

      <section className="card table-card" aria-labelledby="vehicles-title">
        <div className="table-head">
          <HistoryIcon />
          <h2 id="vehicles-title">Registered Vehicles</h2>
          <span className="count">{total}</span>
        </div>
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Vehicle ID</th>
                <th>Plate Number</th>
                <th>Vehicle Type</th>
                <th>Capacity</th>
                <th>Hauler</th>
                <th>Registered</th>
              </tr>
            </thead>
            <tbody>
              {vehicles.map((v) => (
                <tr key={v.vehicle_code}>
                  <td className="code">{v.vehicle_code}</td>
                  <td className="plate">{v.plate_number}</td>
                  <td>{v.vehicle_type}</td>
                  <td>{Number(v.capacity_mt).toFixed(2)} MT</td>
                  <td>{v.hauler_name}</td>
                  <td className="muted-cell">{v.date_of_registration}</td>
                </tr>
              ))}
              {listLoaded && vehicles.length === 0 && (
                <tr><td colSpan={6} className="empty-cell">No vehicles registered yet. Use the form above to register one.</td></tr>
              )}
              {!listLoaded && (
                <tr><td colSpan={6} className="empty-cell">Loading vehicles...</td></tr>
              )}
            </tbody>
          </table>
        </div>
        {total > vehicles.length && (
          <p className="table-foot">Showing the latest {vehicles.length} of {total} vehicles.</p>
        )}
      </section>
    </>
  );
}