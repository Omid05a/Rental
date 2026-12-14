import { Clock } from "lucide-react";
import { useState } from "react";

import type { Availability } from "@/lib/vehicles";

const TIME = new Intl.DateTimeFormat("fa-IR", {
  hour: "2-digit",
  minute: "2-digit",
});
const DAY_AND_TIME = new Intl.DateTimeFormat("fa-IR", {
  month: "long",
  day: "numeric",
  hour: "2-digit",
  minute: "2-digit",
});

const LABEL = {
  reserved: "رزرو شده",
  rented: "در حال اجاره",
} as const;

function formatMoment(iso: string) {
  const date = new Date(iso);
  const sameDay = date.toDateString() === new Date().toDateString();
  return sameDay ? `ساعت ${TIME.format(date)}` : DAY_AND_TIME.format(date);
}

// Tells why a vehicle on the map is not free now and when it should be free.
export function AvailabilityNote({
  availability,
}: {
  availability: Availability;
}) {
  // Read the clock once on mount so that rendering stays pure.
  const [now] = useState(() => Date.now());

  if (
    availability.state === "available" ||
    !availability.busy_until ||
    !availability.free_by
  ) {
    return null;
  }

  const stillBusy = new Date(availability.busy_until).getTime() > now;
  const freeBy = formatMoment(availability.free_by);

  let detail: string;
  if (availability.overdue) {
    detail = "زمان بازگشت گذشته است و زمان دقیق آزاد شدن مشخص نیست.";
  } else if (stillBusy) {
    detail = `تا ${formatMoment(availability.busy_until)} اجاره است. با احتمال تأخیر، حداکثر تا ${freeBy} آزاد می‌شود.`;
  } else {
    detail = `به‌زودی آزاد می‌شود (حداکثر تا ${freeBy}).`;
  }

  return (
    <div
      role="status"
      className="animate-fade-in flex items-start gap-2 rounded-2xl bg-card p-3 text-sm"
    >
      <Clock className="mt-0.5 size-4 shrink-0 text-primary" />
      <p className="text-muted-foreground">
        <strong className="text-foreground">
          {LABEL[availability.state]}
        </strong>
        {" · "}
        {detail}
      </p>
    </div>
  );
}
