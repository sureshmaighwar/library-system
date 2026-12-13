"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";

import { Button } from "@/components/ui/button";
import { errorMessage, post } from "@/lib/client";

export function StockButtons({ itemId }: { itemId: string }) {
  const router = useRouter();
  const [error, setError] = useState<string | null>(null);
  const [pending, setPending] = useState<string | null>(null);

  async function adjust(action: "ADDED" | "LOST" | "DAMAGED") {
    setPending(action);
    setError(null);
    try {
      await post(`/items/${itemId}/stock/`, { quantity: 1, action, reason: null });
      router.refresh();
    } catch (caught) {
      setError(errorMessage(caught));
    } finally {
      setPending(null);
    }
  }

  return (
    <div className="grid gap-2">
      <div className="flex flex-wrap gap-2">
        <Button type="button" variant="outline" disabled={pending !== null} onClick={() => adjust("ADDED")}>
          {pending === "ADDED" ? "Adding…" : "Add copy"}
        </Button>
        <Button type="button" variant="outline" disabled={pending !== null} onClick={() => adjust("LOST")}>
          {pending === "LOST" ? "Saving…" : "Lost"}
        </Button>
        <Button type="button" variant="outline" disabled={pending !== null} onClick={() => adjust("DAMAGED")}>
          {pending === "DAMAGED" ? "Saving…" : "Damaged"}
        </Button>
      </div>
      {error ? <p className="text-sm text-red-500">{error}</p> : null}
    </div>
  );
}
