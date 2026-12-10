"use client";

import { ChevronUp, LocateFixed } from "lucide-react";
import dynamic from "next/dynamic";
import { useEffect, useMemo, useState, type CSSProperties } from "react";

import type { LatLng } from "@/components/map/location-picker";
import { AvailabilityNote } from "@/components/availability-note";
import { VehicleCard } from "@/components/vehicle-card";
import { apiFetch } from "@/lib/api";
import { useRequireAuth } from "@/lib/auth";
import { getErrorMessage } from "@/lib/errors";
import { toFa } from "@/lib/format";
import type { Paginated, PublicVehicle, VehicleKind } from "@/lib/vehicles";

// Leaflet needs the browser, so the map is loaded on the client only.
const ExploreMap = dynamic(() => import("@/components/map/explore-map"), {
  ssr: false,
  loading: () => <div className="skeleton size-full rounded-none" />,
});

type Kind = "all" | VehicleKind;

type SearchResult = {
  query: string;
  items: PublicVehicle[];
  error: string | null;
};

const KIND_OPTIONS: { value: Kind; label: string }[] = [
  { value: "all", label: "همه" },
  { value: "car", label: "خودرو" },
  { value: "bike", label: "دوچرخه" },
];

const NO_ITEMS: PublicVehicle[] = [];

function buildQuery(kind: Kind, point: LatLng | null) {
  const params = new URLSearchParams({ page_size: "50" });
  if (kind !== "all") params.set("kind", kind);
  if (point) {
    params.set("lat", String(point.lat));
    params.set("lng", String(point.lng));
    params.set("radius_km", "25");
  }
  return params.toString();
}

export default function ExplorePage() {
  const { user, ready } = useRequireAuth();

  const [kind, setKind] = useState<Kind>("all");
  const [userPoint, setUserPoint] = useState<LatLng | null>(null);
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [expanded, setExpanded] = useState(false);
  const [locating, setLocating] = useState(false);
  const [locationError, setLocationError] = useState<string | null>(null);
  const [result, setResult] = useState<SearchResult | null>(null);
  // Bumped every minute so reserved and rented vehicles stay up to date.
  const [refreshTick, setRefreshTick] = useState(0);

  const query = useMemo(() => buildQuery(kind, userPoint), [kind, userPoint]);

  useEffect(() => {
    let active = true;
    apiFetch<Paginated<PublicVehicle>>(`/vehicles/?${query}`)
      .then((data) => {
        if (active) setResult({ query, items: data.results, error: null });
      })
      .catch((err) => {
        if (!active) return;
        // A failed background refresh keeps the vehicles that are already shown.
        setResult((previous) =>
          previous && previous.query === query && !previous.error
            ? previous
            : { query, items: NO_ITEMS, error: getErrorMessage(err) },
        );
      });
    return () => {
      active = false;
    };
  }, [query, refreshTick]);

  useEffect(() => {
    const timer = window.setInterval(
      () => setRefreshTick((value) => value + 1),
      60_000,
    );
    return () => window.clearInterval(timer);
  }, []);

  const loading = result?.query !== query;
  const items = result?.items ?? NO_ITEMS;
  const selected = items.find((vehicle) => vehicle.id === selectedId) ?? null;

  function selectVehicle(id: number | null) {
    setSelectedId(id);
    if (id !== null) setExpanded(false);
  }

  function locateMe() {
    if (!navigator.geolocation) {
      setLocationError("مرورگر شما از موقعیت‌یابی پشتیبانی نمی‌کند.");
      return;
    }
    setLocating(true);
    setLocationError(null);
    navigator.geolocation.getCurrentPosition(
      (position) => {
        setUserPoint({
          lat: position.coords.latitude,
          lng: position.coords.longitude,
        });
        setSelectedId(null);
        setLocating(false);
      },
      () => {
        setLocationError(
          "دسترسی به موقعیت شما ممکن نشد. اجازه موقعیت‌یابی مرورگر را بررسی کنید.",
        );
        setLocating(false);
      },
      { enableHighAccuracy: true, timeout: 10000 },
    );
  }

  if (!ready || !user) {
    return <div className="skeleton h-[calc(100dvh-5rem)] rounded-none" />;
  }

  const selectedIsBusy =
    selected !== null && selected.availability.state !== "available";
  const sheetHeight = expanded
    ? "h-[68%]"
    : selected
      ? selectedIsBusy
        ? "h-72"
        : "h-56"
      : "h-36";

  return (
    <div className="relative h-[calc(100dvh-5rem)] w-full overflow-hidden bg-background">
      <div className="absolute inset-0 isolate">
        <ExploreMap
          vehicles={items}
          selectedId={selectedId}
          userPoint={userPoint}
          onSelect={selectVehicle}
        />
      </div>

      <div className="animate-fade-up absolute inset-x-0 top-0 z-10 flex items-center gap-2 p-4 pt-6">
        <div
          role="group"
          aria-label="نوع وسیله"
          className="flex flex-1 gap-2 overflow-x-auto"
        >
          {KIND_OPTIONS.map((option) => (
            <button
              key={option.value}
              type="button"
              aria-pressed={kind === option.value}
              onClick={() => {
                setKind(option.value);
                setSelectedId(null);
              }}
              className={`press h-10 shrink-0 rounded-full px-5 text-sm font-medium shadow-lg ${
                kind === option.value
                  ? "bg-primary text-primary-foreground"
                  : "bg-background/90 text-foreground hover:bg-background"
              }`}
            >
              {option.label}
            </button>
          ))}
        </div>

        <button
          type="button"
          onClick={locateMe}
          disabled={locating}
          aria-label="موقعیت من"
          className="press flex size-10 shrink-0 items-center justify-center rounded-full bg-background/90 shadow-lg hover:bg-background disabled:opacity-60"
        >
          <LocateFixed
            className={`size-5 ${locating ? "animate-spin text-primary" : ""}`}
          />
        </button>
      </div>

      {locationError ? (
        <p
          role="alert"
          className="animate-fade-up absolute inset-x-4 top-20 z-10 rounded-2xl bg-background/95 p-3 text-sm text-destructive shadow-lg"
        >
          {locationError}
        </p>
      ) : null}

      <section
        className={`animate-slide-up absolute inset-x-0 bottom-0 z-10 flex flex-col rounded-t-3xl bg-background shadow-[0_-8px_24px_rgba(0,0,0,0.5)] transition-[height] duration-300 ease-out ${sheetHeight}`}
      >
        <button
          type="button"
          onClick={() => setExpanded((value) => !value)}
          aria-expanded={expanded}
          className="flex flex-col items-center gap-2 px-6 pb-3 pt-3"
        >
          <span className="h-1.5 w-10 rounded-full bg-white/25" />
          <span className="flex w-full items-center justify-between text-sm">
            <strong>
              {loading
                ? "در حال جستجو…"
                : `${toFa(items.length)} وسیله${userPoint ? " نزدیک شما" : ""}`}
            </strong>
            <ChevronUp
              className={`size-5 transition-transform duration-300 ${
                expanded ? "rotate-180" : ""
              }`}
            />
          </span>
        </button>

        <div className="flex-1 overflow-y-auto px-4 pb-4">
          {result?.error ? (
            <p role="alert" className="px-2 text-sm text-destructive">
              {result.error}
            </p>
          ) : null}

          {!result?.error && !loading && items.length === 0 ? (
            <p className="animate-fade-in px-2 text-center text-sm text-muted-foreground">
              وسیله‌ای پیدا نشد. فیلتر را تغییر دهید.
            </p>
          ) : null}

          {expanded ? (
            loading ? (
              <ul className="flex flex-col gap-3" aria-hidden="true">
                {[0, 1, 2].map((n) => (
                  <li key={n} className="skeleton h-30 rounded-3xl" />
                ))}
              </ul>
            ) : (
              <ul className="flex flex-col gap-3">
                {items.map((vehicle, index) => (
                  <li
                    key={vehicle.id}
                    className="stagger flex flex-col gap-2"
                    style={{ "--i": Math.min(index, 8) } as CSSProperties}
                  >
                    <VehicleCard
                      vehicle={vehicle}
                      highlighted={vehicle.id === selectedId}
                    />
                    <AvailabilityNote availability={vehicle.availability} />
                  </li>
                ))}
              </ul>
            )
          ) : selected ? (
            <div key={selected.id} className="animate-fade-up flex flex-col gap-2">
              <VehicleCard vehicle={selected} highlighted />
              <AvailabilityNote availability={selected.availability} />
            </div>
          ) : items.length > 0 ? (
            <p className="animate-fade-in px-2 text-center text-sm text-muted-foreground">
              روی یک قیمت در نقشه بزنید یا فهرست را باز کنید.
            </p>
          ) : null}
        </div>
      </section>
    </div>
  );
}
