"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";

import { notify } from "@/components/providers/ToastProvider";
import { Button } from "@/components/ui/button";
import { errorMessage, post } from "@/lib/client";

export function RenewButton({ loanId, disabled = false }: { loanId: string; disabled?: boolean }) {
  const router = useRouter();
  const [error, setError] = useState<string | null>(null);
  const [pending, setPending] = useState(false);

  async function onRenew() {
    setPending(true);
    setError(null);
    try {
      await post("/renew/", { loan_id: Number(loanId) });
      notify("success", "Loan renewed", "The due date moved forward 14 days.");
      router.refresh();
    } catch (caught) {
      const message = errorMessage(caught);
      setError(message);
      notify("error", "Could not renew", message);
    } finally {
      setPending(false);
    }
  }

  return (
    <div className="grid gap-2">
      <Button type="button" variant="outline" onClick={onRenew} disabled={disabled || pending}>
        {pending ? "Renewing…" : "Renew"}
      </Button>
      {error ? <p className="text-sm text-red-500">{error}</p> : null}
    </div>
  );
}
