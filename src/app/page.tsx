import { connection } from "next/server";
import { Suspense } from "react";

import { ItemCard } from "@/components/features/ItemCard";
import { CardSkeleton } from "@/components/features/LoadingSkeleton";
import { PublicHeader } from "@/components/layout/PublicHeader";
import { listCatalogue } from "@/lib/data";
import { getCurrentUser } from "@/lib/session";

export default function HomePage() {
  return (
    <Suspense fallback={<CardSkeleton />}>
      <HomeShelf />
    </Suspense>
  );
}

async function HomeShelf() {
  await connection();
  // Session + catalogue ek saath — sequential delay khatam
  const [user, catalogue] = await Promise.all([
    getCurrentUser(),
    listCatalogue({ page: 1, pageSize: 24 }),
  ]);
  const { items, total } = catalogue;

  return (
    <div className="min-h-screen">
      <PublicHeader user={user} />
      <main className="mx-auto grid w-full max-w-6xl gap-6 px-4 py-8 sm:px-6">
        <div>
          <h1 className="text-3xl font-semibold tracking-tight text-slate-900">The shelf</h1>
          <p className="mt-1 text-sm text-slate-500">
            {total} {total === 1 ? "book" : "books"}. Open one to borrow it.
          </p>
        </div>
        {items.length === 0 ? (
          <p className="rounded-2xl border border-slate-200 bg-white p-8 text-center text-sm text-slate-500 shadow-sm">
            The catalogue is empty for now. A librarian will be adding titles shortly.
          </p>
        ) : (
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
            {items.map((item) => (
              <ItemCard key={item.id} item={item} />
            ))}
          </div>
        )}
      </main>
    </div>
  );
}