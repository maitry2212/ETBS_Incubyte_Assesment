import type {
  AuthResponse,
  BookingItem,
  EventFilters,
  EventItem,
  EventPayload,
  User,
} from "./types";

const BASE_URL = ((import.meta.env.VITE_API_URL as string | undefined) ?? "").replace(/\/+$/, "");

export class ApiError extends Error {
  status: number;
  code: string;

  constructor(status: number, code: string, message: string) {
    super(message);
    this.status = status;
    this.code = code;
  }
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const token = localStorage.getItem("etbs_token");
  const headers = new Headers(options.headers);
  if (options.body && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }
  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }

  const res = await fetch(`${BASE_URL}${path}`, { ...options, headers });
  if (res.status === 204) {
    return undefined as T;
  }

  const data = await res.json().catch(() => null);
  if (!res.ok) {
    const err = data?.error;
    throw new ApiError(
      res.status,
      err?.code ?? "REQUEST_FAILED",
      err?.message ?? "Something went wrong"
    );
  }
  return data as T;
}

export const registerApi = (name: string, email: string, password: string) =>
  request<User>("/api/auth/register", {
    method: "POST",
    body: JSON.stringify({ name, email, password }),
  });

export const loginApi = (email: string, password: string) =>
  request<AuthResponse>("/api/auth/login", {
    method: "POST",
    body: JSON.stringify({ email, password }),
  });

export const listEventsApi = () => request<EventItem[]>("/api/events");

export const searchEventsApi = (filters: EventFilters) => {
  const params = new URLSearchParams();
  Object.entries(filters).forEach(([key, val]) => {
    if (val !== undefined && val !== "") {
      if (key === "dateFrom" || key === "dateTo") {
        params.set(key, new Date(val).toISOString());
      } else {
        params.set(key, val);
      }
    }
  });
  const qs = params.toString();
  return request<EventItem[]>(qs ? `/api/events/search?${qs}` : "/api/events");
};

export const createEventApi = (payload: EventPayload) =>
  request<EventItem>("/api/events", {
    method: "POST",
    body: JSON.stringify(payload),
  });

export const updateEventApi = (id: number, payload: Omit<EventPayload, "seatsAvailable">) =>
  request<EventItem>(`/api/events/${id}`, {
    method: "PUT",
    body: JSON.stringify(payload),
  });

export const deleteEventApi = (id: number) =>
  request<void>(`/api/events/${id}`, { method: "DELETE" });

export const addSeatsApi = (id: number, seats: number) =>
  request<EventItem>(`/api/events/${id}/add-seats`, {
    method: "POST",
    body: JSON.stringify({ seats }),
  });

export const bookEventApi = (id: number, tickets: number) =>
  request<BookingItem>(`/api/events/${id}/book`, {
    method: "POST",
    body: JSON.stringify({ tickets }),
  });

export const myBookingsApi = () => request<BookingItem[]>("/api/bookings/me");

export const cancelBookingApi = (id: number) =>
  request<BookingItem>(`/api/bookings/${id}/cancel`, { method: "POST" });
