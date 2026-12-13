import type { Metadata } from "next";
import { connection } from "next/server";
import { Suspense } from "react";

import { EmptyState } from "@/components/features/EmptyState";
import { LoanCard } from "@/components/features/LoanCard";
import { ListSkeleton } from "@/components/features/LoadingSkeleton";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { listMyLoans, listMyReservations } from "@/lib/data";

export const metadata: Metadata = { title: "My Loans" };

export default function MyLoansPage() {
  return (
    <Suspense fallback={<ListSkeleton />}>
      <MyLoans />
    </Suspense>
  );
}

async function MyLoans() {
  await connection();
  const [{ open, returned }, reservations] = await Promise.all([
    listMyLoans(),
    listMyReservations(),
  ]);

  // A title with an open queue place cannot be renewed, so the button is
  // turned off and the backend confirms it if it is tried anyway.
  const reservedItemIds = new Set(
    reservations
      .filter((reservation) => reservation.status === "OPEN" && reservation.item)
      .map((reservation) => reservation.item!.id),
  );

  return (
    <div className="grid gap-4">
      {open.length === 0 && returned.length === 0 ? (
        <EmptyState
          variant="no-loans"
          title="You haven't borrowed any books yet"
          href="/catalogue"
          actionLabel="Browse the catalogue"
        />
      ) : (
        <Tabs defaultValue="active">
          <TabsList className="rounded-xl">
            <TabsTrigger value="active" className="rounded-lg px-4">
              Active Loans
            </TabsTrigger>
            <TabsTrigger value="history" className="rounded-lg px-4">
              History
            </TabsTrigger>
          </TabsList>
          <TabsContent value="active" className="mt-4 grid gap-4">
            {open.length === 0 ? (
              <EmptyState variant="no-loans" title="No books are out right now." description="Returned books stay in History." />
            ) : (
              open.map((loan) => (
                <LoanCard
                  key={loan.id}
                  loan={loan}
                  canRenew
                  hasReservation={reservedItemIds.has(loan.item.id)}
                />
              ))
            )}
          </TabsContent>
          <TabsContent value="history" className="mt-4 grid gap-4">
            {returned.length === 0 ? (
              <EmptyState variant="no-loans" title="No returned loans yet." description="Books you bring back will be listed here." />
            ) : (
              returned.map((loan) => <LoanCard key={loan.id} loan={loan} />)
            )}
          </TabsContent>
        </Tabs>
      )}
    </div>
  );
}
