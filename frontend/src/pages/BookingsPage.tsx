import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { ApiError, cancelBookingApi, myBookingsApi } from "../api";
import type { BookingItem } from "../types";

export function BookingsPage({ onNotify }: { onNotify: (msg: string) => void }) {
  const [bookings, setBookings] = useState<BookingItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [confirmTarget, setConfirmTarget] = useState<BookingItem | null>(null);
  const [cancelling, setCancelling] = useState(false);

  const loadBookings = async () => {
    setLoading(true);
    setError("");
    try {
      setBookings(await myBookingsApi());
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to load bookings");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void loadBookings();
  }, []);

  const handleCancel = async () => {
    if (!confirmTarget) return;
    setCancelling(true);
    setError("");
    try {
      const updated = await cancelBookingApi(confirmTarget.id);
      setBookings((prev) => prev.map((b) => (b.id === updated.id ? updated : b)));
      onNotify(`Booking for ${confirmTarget.eventName} cancelled`);
      setConfirmTarget(null);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to cancel booking");
    } finally {
      setCancelling(false);
    }
  };

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">My Bookings</h1>
        <p className="text-sm text-slate-500">View your ticket bookings and cancel before the event starts.</p>
      </div>

      {error && (
        <div role="alert" className="rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700">
          {error}
        </div>
      )}

      {loading ? (
        <div className="space-y-3">
          {[1, 2].map((i) => (
            <div key={i} className="h-24 animate-pulse rounded-xl border border-slate-200 bg-white" />
          ))}
        </div>
      ) : bookings.length === 0 ? (
        <div className="rounded-xl border border-dashed border-slate-300 bg-white p-10 text-center text-sm text-slate-500">
          You have no bookings yet.{" "}
          <Link to="/events" className="font-medium text-indigo-600 hover:underline">
            Browse events
          </Link>
        </div>
      ) : (
        <div className="space-y-3">
          {bookings.map((b) => (
            <div key={b.id} className="flex flex-col justify-between gap-4 rounded-xl border border-slate-200 bg-white p-5 shadow-sm sm:flex-row sm:items-center">
              <div>
                <div className="flex items-center gap-2">
                  <h2 className="font-semibold text-slate-900">{b.eventName}</h2>
                  <span
                    className={`rounded-full px-2.5 py-0.5 text-xs font-medium ${
                      b.status === "CONFIRMED"
                        ? "bg-emerald-100 text-emerald-700"
                        : "bg-slate-200 text-slate-600"
                    }`}
                  >
                    {b.status}
                  </span>
                </div>
                <p className="mt-1 text-sm text-slate-600">
                  {b.venue} · {new Date(b.dateTime).toLocaleString()}
                </p>
                <p className="mt-1 text-xs text-slate-500">
                  {b.tickets} ticket(s) · Total ₹{b.totalPrice.toFixed(2)} · Booked {new Date(b.bookedAt).toLocaleString()}
                </p>
              </div>

              {b.canCancel && (
                <button
                  type="button"
                  onClick={() => setConfirmTarget(b)}
                  className="self-start rounded-lg border border-red-200 px-3 py-1.5 text-sm font-medium text-red-600 hover:bg-red-50 sm:self-center"
                >
                  Cancel Booking
                </button>
              )}
            </div>
          ))}
        </div>
      )}

      {confirmTarget && (
        <div role="dialog" aria-modal="true" className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4">
          <div className="w-full max-w-sm rounded-2xl bg-white p-6 shadow-xl">
            <h2 className="text-lg font-bold text-slate-900">Cancel Booking?</h2>
            <p className="mt-2 text-sm text-slate-600">
              Cancel {confirmTarget.tickets} ticket(s) for <strong>{confirmTarget.eventName}</strong>? Seats will be returned.
            </p>
            <div className="mt-5 flex justify-end gap-2">
              <button
                type="button"
                onClick={() => setConfirmTarget(null)}
                className="rounded-lg border border-slate-300 px-4 py-2 text-sm font-medium text-slate-700"
              >
                Keep
              </button>
              <button
                type="button"
                disabled={cancelling}
                onClick={() => void handleCancel()}
                className="rounded-lg bg-red-600 px-4 py-2 text-sm font-medium text-white hover:bg-red-700 disabled:opacity-50"
              >
                {cancelling ? "Cancelling..." : "Confirm Cancel"}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
