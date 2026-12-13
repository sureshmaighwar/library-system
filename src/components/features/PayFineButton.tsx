"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";

import { notify } from "@/components/providers/ToastProvider";
import { Button } from "@/components/ui/button";
import { errorMessage, post } from "@/lib/client";

export function PayFineButton({ loanId }: { loanId: string }) {
  const router = useRouter();
  const [error, setError] = useState<string | null>(null);
  const [pending, setPending] = useState(false);

  async function onPay() {
    setPending(true);
    setError(null);
    try {
      await post("/fines/pay/", { loan_id: Number(loanId) });
      notify("success", "Fine marked paid");
      router.refresh();
    } catch (caught) {
      const message = errorMessage(caught);
      setError(message);
      notify("error", "Could not mark paid", message);
    } finally {
      setPending(false);
    }
  }

  return (
    <div className="grid gap-2">
      <Button type="button" variant="outline" onClick={onPay} disabled={pending}>
        {pending ? "Saving…" : "Mark paid"}
      </Button>
      {error ? <p className="text-sm text-red-500">{error}</p> : null}
    </div>
  );
}
