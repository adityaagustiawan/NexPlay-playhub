import { lazy, Suspense } from "react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { BrowserRouter, Route, Routes, Navigate } from "react-router-dom";
import { Toaster as Sonner } from "@/components/ui/sonner";
import { Toaster } from "@/components/ui/toaster";
import { TooltipProvider } from "@/components/ui/tooltip";
import { AuthProvider } from "@/hooks/useAuth";
import { RequireAuth } from "@/components/RequireAuth";
import { RequireAdmin } from "@/components/RequireAdmin";
import { FreeTierOnly } from "@/components/FreeTierOnly";
import { SeasonalEventLayer } from "@/components/SeasonalEventLayer";
import Landing from "./pages/Landing";

// Route pages are code-split: the heavy editor / dashboard / admin bundles load
// only when their route is opened, keeping the first paint small.
const Library = lazy(() => import("./pages/Library"));
const Explore = lazy(() => import("./pages/Explore"));
const Create = lazy(() => import("./pages/Create"));
const Creator = lazy(() => import("./pages/Creator"));
const Play = lazy(() => import("./pages/Play"));
const Friends = lazy(() => import("./pages/Friends"));
const TopUp = lazy(() => import("./pages/TopUp"));
const Login = lazy(() => import("./pages/Login"));
const Signup = lazy(() => import("./pages/Signup"));
const Profile = lazy(() => import("./pages/Profile"));
const Admin = lazy(() => import("./pages/Admin"));
const DevCoins = lazy(() => import("./pages/DevCoins"));
const GameDetail = lazy(() => import("./pages/GameDetail"));
const NotFound = lazy(() => import("./pages/NotFound"));
const Studio = lazy(() => import("./pages/Studio"));
const AutumnEvent = lazy(() => import("./pages/AutumnEvent"));
const Autumn = lazy(() => import("./pages/Autumn"));

const queryClient = new QueryClient();

/** Shown while a route chunk downloads. */
const RouteFallback = () => (
  <div className="flex min-h-screen items-center justify-center bg-background">
    <div className="h-8 w-8 animate-spin rounded-full border-2 border-primary border-t-transparent" />
  </div>
);

/**
 * Landing (nexconsole) or the editor (Nexstudio) depending on the hostname.
 * The same build serves both sites; any nexstudio* host lands in the editor
 * (e.g. getnexstudio.vercel.app, nexstudio-mu.vercel.app).
 */
const RootRoute = () => {
  if (typeof window !== "undefined" && window.location.hostname.includes("nexstudio")) {
    return <Navigate to="/studio" replace />;
  }
  return <Landing />;
};

const App = () => (
  <QueryClientProvider client={queryClient}>
    <TooltipProvider>
      <Toaster />
      <Sonner />
      <BrowserRouter>
        <AuthProvider>
          {/* Seasonal theme + event effects wrap every page */}
          <SeasonalEventLayer />
          <Suspense fallback={<RouteFallback />}>
            <Routes>
            <Route path="/" element={<RootRoute />} />
            <Route path="/studio" element={<Studio />} />
            <Route path="/autumn" element={<Autumn />} />
            <Route path="/library" element={<Library />} />
            <Route path="/explore" element={<Explore />} />
            <Route path="/create" element={<FreeTierOnly><Create /></FreeTierOnly>} />
            <Route path="/creator" element={<RequireAuth><Creator /></RequireAuth>} />
            <Route path="/play/:gameKey" element={<Play />} />
            <Route path="/friends" element={<Friends />} />
            <Route path="/topup" element={<RequireAuth><TopUp /></RequireAuth>} />
            <Route path="/login" element={<Login />} />
            <Route path="/signup" element={<Signup />} />
            <Route path="/profile" element={<RequireAuth><Profile /></RequireAuth>} />
            <Route path="/admin" element={<RequireAdmin><Admin /></RequireAdmin>} />
            <Route
              path="/devcoins"
              element={<RequireAuth><DevCoins /></RequireAuth>}
            />
            <Route path="/game/:id" element={<GameDetail />} />
            <Route path="/autumn-event" element={<AutumnEvent />} />
            <Route path="*" element={<NotFound />} />
            </Routes>
          </Suspense>
        </AuthProvider>
      </BrowserRouter>
    </TooltipProvider>
  </QueryClientProvider>
);

export default App;
