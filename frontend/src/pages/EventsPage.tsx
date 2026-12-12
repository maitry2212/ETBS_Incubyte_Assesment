import { useEffect, useState, type FormEvent } from "react";
import { ApiError, bookEventApi, searchEventsApi } from "../api";
import type { EventFilters, EventItem } from "../types";

const EMPTY_FILTERS: EventFilters = {
  q: "",
  venue: "",
  category: "",
  dateFrom: "",
  dateTo: "",
  minPrice: "",
  maxPrice: "",
};

const CATEGORY_COLORS: Record<string, string> = {
  concert: "bg-purple-100 text-purple-700",
  conference: "bg-blue-100 text-blue-700",
  sports: "bg-emerald-100 text-emerald-700",
  theatre: "bg-amber-100 text-amber-700",
};

export function EventsPage({ onNotify }: { onNotify: (msg: string) => void }) {
  const [events, setEvents] = useState<EventItem[]>([]);
  const [filters, setFilters] = useState<EventFilters>(EMPTY_FILTERS);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const [selectedEvent, setSelectedEvent] = useState<EventItem | null>(null);
  const [tickets, setTickets] = useState(1);
  const [bookError, setBookError] = useState("");
  const [bookingLoading, setBookingLoading] = useState(false);

  const loadEvents = async (activeFilters: EventFilters) => {
    setLoading(true);
    setError("");
    try {
      const data = await searchEventsApi(activeFilters);
      setEvents(data);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to load events");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void loadEvents(EMPTY_FILTERS);
  }, []);

  const handleSearch = (e: FormEvent) => {
    e.preventDefault();
    void loadEvents(filters);
  };

  const handleClear = () => {
    setFilters(EMPTY_FILTERS);
    void loadEvents(EMPTY_FILTERS);
  };

  const openBookModal = (event: EventItem) => {
    setSelectedEvent(event);
    setTickets(1);
    setBookError("");
  };

  const handleBook = async () => {
    if (!selectedEvent) return;
    setBookingLoading(true);
    setBookError("");
    try {
      await bookEventApi(selectedEvent.id, tickets);
      onNotify(`Booked ${tickets} ticket(s) for ${selectedEvent.name}`);
      setSelectedEvent(null);
      await loadEvents(filters);
    } catch (err) {
      setBookError(err instanceof ApiError ? err.message : "Booking failed");
    } finally {
      setBookingLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Upcoming Events</h1>
        <p className="text-sm text-slate-500">Browse and book tickets for upcoming events.</p>
      </div>

      <form onSubmit={handleSearch} className="grid grid-cols-1 gap-3 rounded-xl border border-slate-200 bg-white p-4 shadow-sm sm:grid-cols-2 lg:grid-cols-4">
        <input
          aria-label="Search by name"
          placeholder="Search event name..."
          value={filters.q ?? ""}
          onChange={(e) => setFilters({ ...filters, q: e.target.value })}
          className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
        />
        <input
          aria-label="Venue"
          placeholder="Venue..."
          value={filters.venue ?? ""}
          onChange={(e) => setFilters({ ...filters, venue: e.target.value })}
          className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
        />
        <select
          aria-label="Category"
          value={filters.category ?? ""}
          onChange={(e) => setFilters({ ...filters, category: e.target.value })}
          className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
        >
          <option value="">All Categories</option>
          <option value="concert">Concert</option>
          <option value="conference">Conference</option>
          <option value="sports">Sports</option>
          <option value="theatre">Theatre</option>
        </select>
        <div className="flex gap-2">
          <input
            aria-label="Min price"
            type="number"
            min="0"
            placeholder="Min ₹"
            value={filters.minPrice ?? ""}
            onChange={(e) => setFilters({ ...filters, minPrice: e.target.value })}
            className="w-1/2 rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
          <input
            aria-label="Max price"
            type="number"
            min="0"
            placeholder="Max ₹"
            value={filters.maxPrice ?? ""}
            onChange={(e) => setFilters({ ...filters, maxPrice: e.target.value })}
            className="w-1/2 rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
        </div>
        <input
          aria-label="Date from"
          type="datetime-local"
          value={filters.dateFrom ?? ""}
          onChange={(e) => setFilters({ ...filters, dateFrom: e.target.value })}
          className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
        />
        <input
          aria-label="Date to"
          type="datetime-local"
          value={filters.dateTo ?? ""}
          onChange={(e) => setFilters({ ...filters, dateTo: e.target.value })}
          className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
        />
        <div className="flex gap-2 sm:col-span-2">
          <button
            type="submit"
            className="flex-1 rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-700"
          >
            Apply Filters
          </button>
          <button
            type="button"
            onClick={handleClear}
            className="rounded-lg border border-slate-300 px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
          >
            Clear
          </button>
        </div>
      </form>

      {error && (
        <div role="alert" className="rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700">
          {error}
        </div>
      )}

      {loading ? (
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-3">
          {[1, 2, 3].map((i) => (
            <div key={i} className="h-48 animate-pulse rounded-xl border border-slate-200 bg-white p-5" />
          ))}
        </div>
      ) : events.length === 0 ? (
        <div className="rounded-xl border border-dashed border-slate-300 bg-white p-10 text-center text-sm text-slate-500">
          No upcoming events match your search.
        </div>
      ) : (
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-3">
          {events.map((event) => {
            const soldOut = event.seatsAvailable <= 0;
            const started = new Date(event.dateTime).getTime() <= Date.now();
            const disabled = soldOut || started;

            return (
              <div key={event.id} className="flex flex-col justify-between rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
                <div>
                  <div className="flex items-center justify-between gap-2">
                    <span className={`rounded-full px-2.5 py-0.5 text-xs font-medium capitalize ${CATEGORY_COLORS[event.category] ?? "bg-slate-100 text-slate-700"}`}>
                      {event.category}
                    </span>
                    <span className="text-xs font-mono text-slate-400">{event.code}</span>
                  </div>
                  <h2 className="mt-3 text-lg font-semibold text-slate-900">{event.name}</h2>
                  <p className="mt-1 text-sm text-slate-600">{event.venue}</p>
                  <p className="mt-1 text-xs text-slate-500">
                    {new Date(event.dateTime).toLocaleString()}
                  </p>
                </div>

                <div className="mt-4 flex items-center justify-between border-t border-slate-100 pt-4">
                  <div>
                    <div className="text-lg font-bold text-slate-900">₹{event.price.toFixed(2)}</div>
                    <div className={`text-xs ${soldOut ? "font-semibold text-red-600" : "text-slate-500"}`}>
                      {soldOut ? "Sold out" : `${event.seatsAvailable} seats left`}
                    </div>
                  </div>
                  <button
                    type="button"
                    disabled={disabled}
                    title={soldOut ? "Sold out" : started ? "Event already started" : "Book tickets"}
                    onClick={() => openBookModal(event)}
                    className="rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-700 disabled:cursor-not-allowed disabled:bg-slate-300"
                  >
                    {soldOut ? "Sold Out" : started ? "Started" : "Book"}
                  </button>
                </div>
              </div>
            );
          })}
        </div>
      )}

      {selectedEvent && (
        <div role="dialog" aria-modal="true" className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4">
          <div className="w-full max-w-md rounded-2xl bg-white p-6 shadow-xl">
            <h2 className="text-lg font-bold text-slate-900">Book Tickets</h2>
            <p className="mt-1 text-sm text-slate-600">{selectedEvent.name} · {selectedEvent.venue}</p>

            <div className="mt-4 flex items-center justify-between rounded-lg bg-slate-50 p-3">
              <span className="text-sm font-medium text-slate-700">Tickets</span>
              <div className="flex items-center gap-3">
                <button
                  type="button"
                  aria-label="Decrease tickets"
                  onClick={() => setTickets((t) => Math.max(1, t - 1))}
                  className="h-8 w-8 rounded border border-slate-300 bg-white font-bold"
                >
                  -
                </button>
                <span className="w-6 text-center font-semibold">{tickets}</span>
                <button
                  type="button"
                  aria-label="Increase tickets"
                  onClick={() => setTickets((t) => Math.min(selectedEvent.seatsAvailable, t + 1))}
                  className="h-8 w-8 rounded border border-slate-300 bg-white font-bold"
                >
                  +
                </button>
              </div>
            </div>

            <div className="mt-3 flex justify-between text-sm">
              <span className="text-slate-600">Total Price</span>
              <span className="font-bold text-slate-900">₹{(selectedEvent.price * tickets).toFixed(2)}</span>
            </div>

            {bookError && (
              <div role="alert" className="mt-3 rounded-lg bg-red-50 px-3 py-2 text-sm text-red-700">
                {bookError}
              </div>
            )}

            <div className="mt-5 flex justify-end gap-2">
              <button
                type="button"
                onClick={() => setSelectedEvent(null)}
                className="rounded-lg border border-slate-300 px-4 py-2 text-sm font-medium text-slate-700"
              >
                Cancel
              </button>
              <button
                type="button"
                disabled={bookingLoading}
                onClick={() => void handleBook()}
                className="rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-700 disabled:opacity-50"
              >
                {bookingLoading ? "Booking..." : "Confirm Booking"}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
