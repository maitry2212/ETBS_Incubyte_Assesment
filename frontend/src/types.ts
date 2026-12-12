export type UserRole = "USER" | "ADMIN";
export type EventCategory = "concert" | "conference" | "sports" | "theatre";
export type BookingStatus = "CONFIRMED" | "CANCELLED";

export interface User {
  id: number;
  name: string;
  email: string;
  role: UserRole;
  createdAt: string;
}

export interface AuthResponse {
  token: string;
  user: User;
}

export interface EventItem {
  id: number;
  code: string;
  name: string;
  venue: string;
  category: EventCategory;
  dateTime: string;
  price: number;
  seatsAvailable: number;
  createdAt: string;
  updatedAt: string;
}

export interface EventPayload {
  code: string;
  name: string;
  venue: string;
  category: EventCategory;
  dateTime: string;
  price: number;
  seatsAvailable?: number;
}

export interface EventFilters {
  q?: string;
  venue?: string;
  category?: string;
  dateFrom?: string;
  dateTo?: string;
  minPrice?: string;
  maxPrice?: string;
}

export interface BookingItem {
  id: number;
  userId: number;
  eventId: number;
  eventName: string;
  venue: string;
  dateTime: string;
  tickets: number;
  totalPrice: number;
  bookedAt: string;
  status: BookingStatus;
  canCancel: boolean;
}
