"use client";

import Link from "next/link";
import { useState } from "react";
import { useRouter } from "next/navigation";

import { notify } from "@/components/providers/ToastProvider";
import { Button, buttonVariants } from "@/components/ui/button";
import { errorMessage, post } from "@/lib/client";
import { cn } from "@/lib/utils";

export function ReserveButton({ itemId, signedIn }: { itemId: string; signedIn: boolean }) {
  const router = useRouter();
  const [error, setError] = useState<string | null>(null);
  const [pending, setPending] = useState(false);
  const callback = `/items/${itemId}`;

  async function onReserve() {
    setPending(true);
    setError(null);
    try {
      await post("/reservations/", { item_id: Number(itemId) });
      notify("success", "Joined the queue", "We will let you know when a copy is ready.");
      router.refresh();
    } catch (caught) {
      const message = errorMessage(caught);
      setError(message);
      notify("error", "Could not reserve", message);
    } finally {
      setPending(false);
    }
  }

  if (!signedIn) {
    return (
      <div className="grid gap-2">
        <Link href={`/login?callbackUrl=${encodeURIComponent(callback)}`} className={cn(buttonVariants())}>
          Sign in to borrow
        </Link>
        <Link href={`/register?callbackUrl=${encodeURIComponent(callback)}`} className={cn(buttonVariants({ variant: "outline" }))}>
          Create account
        </Link>
      </div>
    );
  }

  return (
    <div className="grid gap-2">
      <Button type="button" variant="outline" onClick={onReserve} disabled={pending}>
        {pending ? "Reserving…" : "Join the queue"}
      </Button>
      {error ? <p className="text-sm text-red-500">{error}</p> : null}
    </div>
  );
}
