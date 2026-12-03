"use client";

import L from "leaflet";
import "leaflet/dist/leaflet.css";
import { useEffect, useMemo } from "react";
import {
  MapContainer,
  Marker,
  Polyline,
  TileLayer,
  useMap,
} from "react-leaflet";

import type { LatLngTuple, RoutePoint } from "@/lib/routing";

type Props = {
  destination: RoutePoint;
  origin: RoutePoint | null;
  path: LatLngTuple[] | null;
  /** Draws the line dashed (used for the straight-line fallback). */
  dashed?: boolean;
};

const vehicleIcon = L.divIcon({
  className: "",
  html: '<div style="width:22px;height:22px;border-radius:9999px;background:#ffc700;border:3px solid #111;box-shadow:0 0 0 4px rgba(255,199,0,.35)"></div>',
  iconSize: [22, 22],
  iconAnchor: [11, 11],
});

const userIcon = L.divIcon({
  className: "",
  html: '<div style="width:18px;height:18px;border-radius:9999px;background:#3b82f6;border:3px solid #fff;box-shadow:0 0 0 4px rgba(59,130,246,.35)"></div>',
  iconSize: [18, 18],
  iconAnchor: [9, 9],
});

function FitBounds({ points }: { points: LatLngTuple[] }) {
  const map = useMap();
  useEffect(() => {
    if (points.length > 1) {
      map.fitBounds(L.latLngBounds(points), { padding: [32, 32] });
    } else if (points.length === 1) {
      map.setView(points[0], 16);
    }
  }, [map, points]);
  return null;
}

export default function RouteMap({
  destination,
  origin,
  path,
  dashed = false,
}: Props) {
  const points = useMemo<LatLngTuple[]>(() => {
    if (path && path.length > 1) return path;
    const list: LatLngTuple[] = [[destination.lat, destination.lng]];
    if (origin) list.push([origin.lat, origin.lng]);
    return list;
  }, [destination.lat, destination.lng, origin, path]);

  return (
    <MapContainer
      center={[destination.lat, destination.lng]}
      zoom={16}
      scrollWheelZoom={false}
      // On phones a draggable map would trap the page scroll.
      dragging={!L.Browser.mobile}
      zoomControl={false}
      className="size-full"
    >
      <TileLayer
        className="dark-tiles"
        attribution="&copy; OpenStreetMap"
        url="https://tile.openstreetmap.org/{z}/{x}/{y}.png"
      />
      {path && path.length > 1 ? (
        <Polyline
          positions={path}
          pathOptions={{
            color: "#ffc700",
            weight: 5,
            opacity: 0.95,
            dashArray: dashed ? "8 10" : undefined,
          }}
        />
      ) : null}
      {origin ? (
        <Marker position={[origin.lat, origin.lng]} icon={userIcon} />
      ) : null}
      <Marker
        position={[destination.lat, destination.lng]}
        icon={vehicleIcon}
      />
      <FitBounds points={points} />
    </MapContainer>
  );
}