"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";

import { notify } from "@/components/providers/ToastProvider";
import { Button } from "@/components/ui/button";
import { errorMessage, post } from "@/lib/client";

export function ReturnButton({ loanId }: { loanId: string }) {
  const router = useRouter();
  const [error, setError] = useState<string | null>(null);
  const [pending, setPending] = useState(false);

  async function onReturn() {
    setPending(true);
    setError(null);
    try {
      await post("/return/", { loan_id: Number(loanId) });
      notify("success", "Book returned", "The copy is back on the shelf.");
      router.refresh();
    } catch (caught) {
      const message = errorMessage(caught);
      setError(message);
      notify("error", "Could not return", message);
    } finally {
      setPending(false);
    }
  }

  return (
    <div className="grid gap-2">
      <Button type="button" variant="outline" onClick={onReturn} disabled={pending}>
        {pending ? "Returning…" : "Return"}
      </Button>
      {error ? <p className="text-sm text-red-500">{error}</p> : null}
    </div>
  );
}
