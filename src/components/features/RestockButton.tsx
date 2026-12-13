"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";

import { notify } from "@/components/providers/ToastProvider";
import { Button } from "@/components/ui/button";
import { errorMessage, post } from "@/lib/client";

export function RestockButton({ itemId }: { itemId: string }) {
  const router = useRouter();
  const [error, setError] = useState<string | null>(null);
  const [pending, setPending] = useState(false);

  async function restock() {
    setPending(true);
    setError(null);
    try {
      await post(`/items/${itemId}/restock/`, { quantity: 1, reason: "Restocked" });
      notify("success", "Copy added");
      router.refresh();
    } catch (caught) {
      const message = errorMessage(caught);
      setError(message);
      notify("error", "Could not restock", message);
    } finally {
      setPending(false);
    }
  }

  return (
    <div className="grid justify-items-end gap-1">
      <Button type="button" variant="outline" className="rounded-xl" disabled={pending} onClick={restock}>
        {pending ? "Restocking…" : "Restock"}
      </Button>
      {error ? <p className="text-sm text-red-500">{error}</p> : null}
    </div>
  );
}
