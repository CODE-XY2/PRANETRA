import React, { useEffect } from "react";
import L from "leaflet";
import { MapContainer, Marker, Popup, TileLayer, useMap } from "react-leaflet";
import "leaflet/dist/leaflet.css";
import { FreshnessBadge, type FreshnessIndicatorData } from "@/components/FreshnessBadge";
import { Badge } from "@/components/ui/badge";
import { formatCurrencyINR } from "@/lib/utils";

function makeMarkerIcon(facilityType: string, color?: "green" | "amber" | "red") {
  const ringColor =
    color === "red" ? "#dc2626" : color === "amber" ? "#d97706" : "#ffffff";
  const bg = facilityType === "dispensary" ? "#12344A" : "#0D9488";
  const radius = facilityType === "dispensary" ? "5px" : "50%";
  return L.divIcon({
    className: "caremesh-map-pin",
    html: `<div style="width:20px;height:20px;border-radius:${radius};background:${bg};border:3px solid ${ringColor};box-shadow:0 2px 6px rgba(18,52,74,0.45);"></div>`,
    iconSize: [20, 20],
    iconAnchor: [10, 10],
  });
}

export interface MapFacilityItem {
  id: string;
  name: string;
  facility_type: string;
  city: string;
  address: string;
  phone?: string;
  latitude: number;
  longitude: number;
  verification_status: string;
  data_freshness?: string;
  freshness_indicator?: FreshnessIndicatorData | null;
  bed_capacity?: {
    available_general_beds: number;
    total_general_beds: number;
    available_icu_beds: number;
    total_icu_beds: number;
  } | null;
  services?: Array<{
    id: string;
    service_name: string;
    indicative_cost_inr: number;
  }>;
  medicine_summary?: Array<{
    id: string;
    medicine_name: string;
    available_units: number;
    unit: string;
    stock_status: string;
  }>;
  stock_notice?: string | null;
}

const FitBoundsHelper: React.FC<{ items: MapFacilityItem[] }> = ({ items }) => {
  const map = useMap();
  useEffect(() => {
    if (items.length > 0) {
      const bounds = L.latLngBounds(items.map((f) => [f.latitude, f.longitude]));
      map.fitBounds(bounds, { padding: [36, 36], maxZoom: 13 });
    }
  }, [items, map]);
  return null;
};

export const FacilityMap: React.FC<{
  facilities: MapFacilityItem[];
  onSelectFacility?: (fac: MapFacilityItem) => void;
  heightClass?: string;
}> = ({ facilities, onSelectFacility, heightClass = "h-[380px]" }) => {
  const center: [number, number] =
    facilities.length > 0 ? [facilities[0].latitude, facilities[0].longitude] : [12.9716, 77.5946];

  return (
    <div className="space-y-2">
      <div className="flex flex-wrap items-center gap-4 text-[11px] text-[#54697a]">
        <span className="inline-flex items-center gap-1.5">
          <span className="inline-block h-3 w-3 rounded-full bg-[#0D9488] border border-white shadow-sm" />
          Hospital
        </span>
        <span className="inline-flex items-center gap-1.5">
          <span className="inline-block h-3 w-3 rounded bg-[#12344A] border border-white shadow-sm" />
          Dispensary
        </span>
        <span className="inline-flex items-center gap-1.5">
          <span className="inline-block h-3 w-3 rounded-full bg-amber-500" />
          Amber/Red Border = Verification Overdue / Outdated
        </span>
      </div>

      <div className={`w-full overflow-hidden rounded-xl border border-[#dce6ee] ${heightClass}`}>
        <MapContainer center={center} zoom={12} className="h-full w-full" scrollWheelZoom={false}>
          <TileLayer
            attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
            url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
          />
          <FitBoundsHelper items={facilities} />
          {facilities.map((fac) => (
            <Marker
              key={fac.id}
              position={[fac.latitude, fac.longitude]}
              icon={makeMarkerIcon(fac.facility_type, fac.freshness_indicator?.color)}
              eventHandlers={{
                click: () => onSelectFacility?.(fac),
              }}
            >
              <Popup>
                <div className="min-w-[230px] space-y-1.5 text-xs">
                  <div className="flex items-center justify-between gap-2">
                    <Badge variant={fac.facility_type === "dispensary" ? "default" : "teal"}>
                      {fac.facility_type.toUpperCase()}
                    </Badge>
                    <FreshnessBadge freshness={fac.freshness_indicator} />
                  </div>
                  <div className="font-bold text-[#12344A]">{fac.name}</div>
                  <div className="text-[#54697a]">{fac.address}</div>
                  {fac.phone && <div className="text-[#203342]">Contact: {fac.phone}</div>}

                  {fac.facility_type === "hospital" && fac.bed_capacity && (
                    <div className="pt-1 font-semibold text-[#075E63]">
                      General: {fac.bed_capacity.available_general_beds}/{fac.bed_capacity.total_general_beds} • ICU:{" "}
                      {fac.bed_capacity.available_icu_beds}/{fac.bed_capacity.total_icu_beds}
                    </div>
                  )}

                  {fac.services && fac.services.length > 0 && (
                    <div className="text-[11px] text-[#425767]">
                      Est. cost from {formatCurrencyINR(Math.min(...fac.services.map((s) => s.indicative_cost_inr)))}
                    </div>
                  )}

                  {fac.facility_type === "dispensary" && (
                    <div className="pt-1 text-[11px]">
                      {fac.stock_notice ? (
                        <span className="font-semibold text-amber-800">{fac.stock_notice}</span>
                      ) : (
                        <span className="font-semibold text-[#075E63]">
                          Verified medicines: {(fac.medicine_summary || []).slice(0, 3).map((m) => m.medicine_name).join(", ") || "Listed in inventory"}
                        </span>
                      )}
                    </div>
                  )}
                </div>
              </Popup>
            </Marker>
          ))}
        </MapContainer>
      </div>
    </div>
  );
};
