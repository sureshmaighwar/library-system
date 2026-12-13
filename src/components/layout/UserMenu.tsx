"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { LogOut } from "lucide-react";

import { errorMessage, post } from "@/lib/client";
import type { SessionUser } from "@/types";

export function UserMenu({ user }: { user: SessionUser }) {
  const router = useRouter();
  const [error, setError] = useState<string | null>(null);
  const [pending, setPending] = useState(false);
  const initial = (user.name ?? user.email ?? "U").trim().charAt(0).toUpperCase();
  const roleLabel = user.role === "LIBRARIAN" ? "Librarian" : "Member";

  async function signOut() {
    setPending(true);
    setError(null);
    try {
      await post("/auth/logout/");
      router.push("/login");
      router.refresh();
    } catch (caught) {
      setError(errorMessage(caught));
      setPending(false);
    }
  }

  return (
    <div className="grid gap-3">
      <div className="flex items-center gap-3">
        <span className="inline-flex size-9 shrink-0 items-center justify-center rounded-full bg-indigo-500 text-sm font-semibold text-white">
          {initial}
        </span>
        <span className="min-w-0">
          <span className="block truncate text-sm font-medium text-slate-900">{user.name}</span>
          <span className="block truncate text-xs text-slate-500">{roleLabel}</span>
        </span>
      </div>
      <button
        type="button"
        disabled={pending}
        onClick={signOut}
        className="flex w-full items-center gap-2 rounded-xl px-2 py-2 text-sm font-medium text-slate-500 transition-all duration-200 hover:bg-[#eef2ff] hover:text-indigo-600 disabled:opacity-60"
      >
        <LogOut className="size-4" />
        {pending ? "Signing out…" : "Sign out"}
      </button>
      {error ? <p className="text-sm text-red-500">{error}</p> : null}
    </div>
  );
}
