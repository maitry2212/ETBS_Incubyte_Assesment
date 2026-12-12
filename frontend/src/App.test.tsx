import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import App from "./App";

const FUTURE_ISO = new Date(Date.now() + 86400_000 * 5).toISOString();

describe("ETBS Frontend", () => {
  beforeEach(() => {
    localStorage.clear();
    window.history.pushState({}, "", "/");
    vi.restoreAllMocks();
  });

  it("renders login page and blocks unauthenticated users", () => {
    render(<App />);
    expect(screen.getByRole("heading", { name: /welcome back/i })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /sign in/i })).toBeInTheDocument();
  });

  it("logs in, loads events, and opens booking modal", async () => {
    const fetchMock = vi.fn(async (input: RequestInfo | URL) => {
      const url = String(input);
      if (url.endsWith("/api/auth/login")) {
        return new Response(
          JSON.stringify({
            token: "jwt-token",
            user: { id: 1, name: "Aarav", email: "a@test.com", role: "USER", createdAt: FUTURE_ISO },
          }),
          { status: 200 }
        );
      }
      if (url.includes("/api/events")) {
        return new Response(
          JSON.stringify([
            {
              id: 10,
              code: "EVT-1",
              name: "Indie Concert",
              venue: "Arena",
              category: "concert",
              dateTime: FUTURE_ISO,
              price: 500,
              seatsAvailable: 5,
              createdAt: FUTURE_ISO,
              updatedAt: FUTURE_ISO,
            },
          ]),
          { status: 200 }
        );
      }
      return new Response(JSON.stringify([]), { status: 200 });
    });
    vi.stubGlobal("fetch", fetchMock);

    render(<App />);

    fireEvent.change(screen.getByLabelText(/email/i), { target: { value: "a@test.com" } });
    fireEvent.change(screen.getByLabelText(/password/i), { target: { value: "Password123" } });
    fireEvent.click(screen.getByRole("button", { name: /sign in/i }));

    await waitFor(() => expect(screen.getByText("Indie Concert")).toBeInTheDocument());
    expect(screen.queryByRole("link", { name: /^admin$/i })).not.toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /^book$/i }));
    const dialog = screen.getByRole("dialog");
    expect(within(dialog).getByText("₹500.00")).toBeInTheDocument();
    fireEvent.click(within(dialog).getByRole("button", { name: /increase tickets/i }));
    expect(within(dialog).getByText("₹1000.00")).toBeInTheDocument();
  });
});
