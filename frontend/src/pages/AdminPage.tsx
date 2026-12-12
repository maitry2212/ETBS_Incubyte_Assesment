import { useEffect, useState, type FormEvent } from "react";
import {
  ApiError,
  addSeatsApi,
  createEventApi,
  deleteEventApi,
  listEventsApi,
  updateEventApi,
} from "../api";
import type { EventCategory, EventItem } from "../types";

interface FormState {
  code: string;
  name: string;
  venue: string;
  category: EventCategory;
  dateTime: string;
  price: string;
  seatsAvailable: string;
}

const BLANK_FORM: FormState = {
  code: "",
  name: "",
  venue: "",
  category: "concert",
  dateTime: "",
  price: "",
  seatsAvailable: "50",
};

function toLocalInput(iso: string) {
  const d = new Date(iso);
  const pad = (n: number) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(d.getMinutes())}`;
}

export function AdminPage({ onNotify }: { onNotify: (msg: string) => void }) {
  const [events, setEvents] = useState<EventItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const [editing, setEditing] = useState<EventItem | null>(null);
  const [showForm, setShowForm] = useState(false);
  const [form, setForm] = useState<FormState>(BLANK_FORM);
  const [formError, setFormError] = useState("");
  const [saving, setSaving] = useState(false);

  const [seatsTarget, setSeatsTarget] = useState<EventItem | null>(null);
  const [seatsToAdd, setSeatsToAdd] = useState("10");

  const load = async () => {
    setLoading(true);
    setError("");
    try {
      setEvents(await listEventsApi());
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to load events");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void load();
  }, []);

  const openCreate = () => {
    setEditing(null);
    setForm(BLANK_FORM);
    setFormError("");
    setShowForm(true);
  };

  const openEdit = (ev: EventItem) => {
    setEditing(ev);
    setForm({
      code: ev.code,
      name: ev.name,
      venue: ev.venue,
      category: ev.category,
      dateTime: toLocalInput(ev.dateTime),
      price: String(ev.price),
      seatsAvailable: String(ev.seatsAvailable),
    });
    setFormError("");
    setShowForm(true);
  };

  const handleSave = async (e: FormEvent) => {
    e.preventDefault();
    setFormError("");
    if (!form.code.trim() || !form.name.trim() || !form.venue.trim() || !form.dateTime) {
      setFormError("All fields are required");
      return;
    }

    setSaving(true);
    try {
      const basePayload = {
        code: form.code.trim(),
        name: form.name.trim(),
        venue: form.venue.trim(),
        category: form.category,
        dateTime: new Date(form.dateTime).toISOString(),
        price: Number(form.price),
      };
      if (editing) {
        await updateEventApi(editing.id, basePayload);
        onNotify("Event updated");
      } else {
        await createEventApi({ ...basePayload, seatsAvailable: Number(form.seatsAvailable) });
        onNotify("Event created");
      }
      setShowForm(false);
      await load();
    } catch (err) {
      setFormError(err instanceof ApiError ? err.message : "Save failed");
    } finally {
      setSaving(false);
    }
  };

  const handleDelete = async (ev: EventItem) => {
    setError("");
    try {
      await deleteEventApi(ev.id);
      onNotify(`Deleted ${ev.name}`);
      await load();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Delete failed");
    }
  };

  const handleAddSeats = async (e: FormEvent) => {
    e.preventDefault();
    if (!seatsTarget) return;
    setError("");
    try {
      await addSeatsApi(seatsTarget.id, Number(seatsToAdd));
      onNotify(`Added ${seatsToAdd} seats to ${seatsTarget.name}`);
      setSeatsTarget(null);
      await load();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to add seats");
    }
  };

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Admin Events</h1>
          <p className="text-sm text-slate-500">Create, edit, delete events, and manage seat capacity.</p>
        </div>
        <button
          type="button"
          onClick={openCreate}
          className="rounded-lg bg-indigo-600 px-4 py-2 text-sm font-semibold text-white hover:bg-indigo-700"
        >
          + Create Event
        </button>
      </div>

      {error && (
        <div role="alert" className="rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700">
          {error}
        </div>
      )}

      {loading ? (
        <div className="h-40 animate-pulse rounded-xl border border-slate-200 bg-white" />
      ) : (
        <div className="overflow-x-auto rounded-xl border border-slate-200 bg-white shadow-sm">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-slate-200 bg-slate-50 text-xs uppercase text-slate-500">
              <tr>
                <th className="px-4 py-3">Code</th>
                <th className="px-4 py-3">Name</th>
                <th className="px-4 py-3">Date</th>
                <th className="px-4 py-3">Price</th>
                <th className="px-4 py-3">Seats</th>
                <th className="px-4 py-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {events.map((ev) => (
                <tr key={ev.id}>
                  <td className="px-4 py-3 font-mono text-xs text-slate-600">{ev.code}</td>
                  <td className="px-4 py-3 font-medium text-slate-900">{ev.name}</td>
                  <td className="px-4 py-3 text-slate-600">{new Date(ev.dateTime).toLocaleDateString()}</td>
                  <td className="px-4 py-3 text-slate-900">₹{ev.price.toFixed(2)}</td>
                  <td className="px-4 py-3 text-slate-700">{ev.seatsAvailable}</td>
                  <td className="space-x-2 px-4 py-3 text-right whitespace-nowrap">
                    <button type="button" onClick={() => setSeatsTarget(ev)} className="text-emerald-700 hover:underline">
                      + Seats
                    </button>
                    <button type="button" onClick={() => openEdit(ev)} className="text-indigo-600 hover:underline">
                      Edit
                    </button>
                    <button type="button" onClick={() => void handleDelete(ev)} className="text-red-600 hover:underline">
                      Delete
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {showForm && (
        <div role="dialog" aria-modal="true" className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4">
          <form onSubmit={handleSave} className="w-full max-w-md space-y-3 rounded-2xl bg-white p-6 shadow-xl">
            <h2 className="text-lg font-bold text-slate-900">{editing ? "Edit Event" : "Create Event"}</h2>
            {formError && (
              <div role="alert" className="rounded-lg bg-red-50 px-3 py-2 text-sm text-red-700">{formError}</div>
            )}
            <input placeholder="Code (e.g. EVT-101)" value={form.code} onChange={(e) => setForm({ ...form, code: e.target.value })} className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm" />
            <input placeholder="Event Name" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm" />
            <input placeholder="Venue" value={form.venue} onChange={(e) => setForm({ ...form, venue: e.target.value })} className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm" />
            <select value={form.category} onChange={(e) => setForm({ ...form, category: e.target.value as EventCategory })} className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm">
              <option value="concert">Concert</option>
              <option value="conference">Conference</option>
              <option value="sports">Sports</option>
              <option value="theatre">Theatre</option>
            </select>
            <input type="datetime-local" value={form.dateTime} onChange={(e) => setForm({ ...form, dateTime: e.target.value })} className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm" />
            <div className="flex gap-2">
              <input type="number" step="0.01" min="0" placeholder="Price (₹)" value={form.price} onChange={(e) => setForm({ ...form, price: e.target.value })} className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm" />
              {!editing && (
                <input type="number" min="0" placeholder="Seats" value={form.seatsAvailable} onChange={(e) => setForm({ ...form, seatsAvailable: e.target.value })} className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm" />
              )}
            </div>
            <div className="flex justify-end gap-2 pt-2">
              <button type="button" onClick={() => setShowForm(false)} className="rounded-lg border border-slate-300 px-4 py-2 text-sm">Cancel</button>
              <button type="submit" disabled={saving} className="rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white">
                {saving ? "Saving..." : "Save"}
              </button>
            </div>
          </form>
        </div>
      )}

      {seatsTarget && (
        <div role="dialog" aria-modal="true" className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4">
          <form onSubmit={handleAddSeats} className="w-full max-w-xs space-y-4 rounded-2xl bg-white p-6 shadow-xl">
            <h2 className="text-lg font-bold text-slate-900">Add Seats · {seatsTarget.name}</h2>
            <input
              type="number"
              min="1"
              value={seatsToAdd}
              onChange={(e) => setSeatsToAdd(e.target.value)}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
            <div className="flex justify-end gap-2">
              <button type="button" onClick={() => setSeatsTarget(null)} className="rounded-lg border border-slate-300 px-4 py-2 text-sm">Cancel</button>
              <button type="submit" className="rounded-lg bg-emerald-600 px-4 py-2 text-sm font-medium text-white">Add</button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
}
