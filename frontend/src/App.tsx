import { useState, type ReactNode } from "react";
import { BrowserRouter, Link, Navigate, Route, Routes } from "react-router-dom";
import { AuthProvider, useAuth } from "./AuthContext";
import { AdminPage } from "./pages/AdminPage";
import { AuthPage } from "./pages/AuthPage";
import { BookingsPage } from "./pages/BookingsPage";
import { EventsPage } from "./pages/EventsPage";

function Protected({ children, adminOnly = false }: { children: ReactNode; adminOnly?: boolean }) {
  const { user, token } = useAuth();
  if (!token || !user) return <Navigate to="/login" replace />;
  if (adminOnly && user.role !== "ADMIN") return <Navigate to="/events" replace />;
  return <>{children}</>;
}

function AppShell() {
  const { user, logout } = useAuth();
  const [toast, setToast] = useState("");
  const [menuOpen, setMenuOpen] = useState(false);

  const notify = (msg: string) => {
    setToast(msg);
    window.setTimeout(() => setToast(""), 3500);
  };

  return (
    <div className="min-h-screen bg-slate-50">
      <header className="sticky top-0 z-40 border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-4 py-3">
          <Link to={user ? "/events" : "/login"} className="text-lg font-bold text-indigo-600">
            ETBS Tickets
          </Link>

          {user && (
            <>
              <button
                type="button"
                aria-label="Toggle menu"
                onClick={() => setMenuOpen((o) => !o)}
                className="rounded border border-slate-300 px-2.5 py-1 text-sm sm:hidden"
              >
                Menu
              </button>

              <nav className="hidden items-center gap-5 text-sm font-medium sm:flex">
                <Link to="/events" className="text-slate-700 hover:text-indigo-600">Events</Link>
                <Link to="/bookings" className="text-slate-700 hover:text-indigo-600">My Bookings</Link>
                {user.role === "ADMIN" && (
                  <Link to="/admin" className="text-slate-700 hover:text-indigo-600">Admin</Link>
                )}
                <span className="text-xs text-slate-400">{user.name} ({user.role})</span>
                <button
                  type="button"
                  onClick={logout}
                  className="rounded-lg border border-slate-300 px-3 py-1 text-slate-700 hover:bg-slate-50"
                >
                  Logout
                </button>
              </nav>
            </>
          )}
        </div>

        {user && menuOpen && (
          <nav className="flex flex-col gap-2 border-t border-slate-200 px-4 py-3 text-sm sm:hidden">
            <Link to="/events" onClick={() => setMenuOpen(false)}>Events</Link>
            <Link to="/bookings" onClick={() => setMenuOpen(false)}>My Bookings</Link>
            {user.role === "ADMIN" && (
              <Link to="/admin" onClick={() => setMenuOpen(false)}>Admin</Link>
            )}
            <button type="button" onClick={logout} className="text-left text-red-600">Logout</button>
          </nav>
        )}
      </header>

      {toast && (
        <div role="status" aria-live="polite" className="mx-auto mt-4 max-w-6xl px-4">
          <div className="rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-2 text-sm text-emerald-800">
            {toast}
          </div>
        </div>
      )}

      <main className="mx-auto max-w-6xl px-4 py-6">
        <Routes>
          <Route path="/login" element={<AuthPage mode="login" />} />
          <Route path="/register" element={<AuthPage mode="register" />} />
          <Route path="/events" element={<Protected><EventsPage onNotify={notify} /></Protected>} />
          <Route path="/bookings" element={<Protected><BookingsPage onNotify={notify} /></Protected>} />
          <Route path="/admin" element={<Protected adminOnly><AdminPage onNotify={notify} /></Protected>} />
          <Route path="*" element={<Navigate to={user ? "/events" : "/login"} replace />} />
        </Routes>
      </main>
    </div>
  );
}

export default function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <AppShell />
      </BrowserRouter>
    </AuthProvider>
  );
}
