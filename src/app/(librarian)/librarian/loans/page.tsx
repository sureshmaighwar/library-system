import type { Metadata } from "next";
import Link from "next/link";
import { connection } from "next/server";
import { Suspense } from "react";

import { EmptyState } from "@/components/features/EmptyState";
import { TableSkeleton } from "@/components/features/LoadingSkeleton";
import { PayFineButton } from "@/components/features/PayFineButton";
import { ReturnConfirmDialog } from "@/components/features/ReturnConfirmDialog";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { listAllLoans } from "@/lib/data";
import { calculateFineCents, formatFine, formatFineAmount } from "@/lib/fines";
import type { LoanSummary } from "@/types";
import { cn, formatDate } from "@/lib/utils";

export const metadata: Metadata = { title: "Loans" };

type LoanFilter = "all" | "open" | "returned" | "overdue";

const TABS: Array<{ status: LoanFilter; label: string }> = [
  { status: "all", label: "All" },
  { status: "open", label: "Active" },
  { status: "returned", label: "Returned" },
  { status: "overdue", label: "Overdue" },
];

type SearchParams = {
  status?: string;
  search?: string;
};

export default function LibrarianLoansPage({ searchParams }: { searchParams: Promise<SearchParams> }) {
  return (
    <Suspense fallback={<TableSkeleton />}>
      <LoansDesk searchParams={searchParams} />
    </Suspense>
  );
}

async function LoansDesk({ searchParams }: { searchParams: Promise<SearchParams> }) {
  await connection();
  const filters = parseFilters(await searchParams);
  const loans = await listAllLoans({
    status: filters.status === "all" ? undefined : filters.status,
    search: filters.search,
  });
  const now = new Date();

  return (
    <div className="grid gap-4">
      <div className="grid gap-1">
        <h1 className="text-2xl font-semibold">Loans</h1>
        <p className="text-sm text-muted-foreground">Every borrow and return, newest first.</p>
      </div>

      <section className="grid gap-4 rounded-2xl border border-slate-200 bg-white p-4 shadow-sm sm:p-6">
        <div className="flex flex-wrap gap-2">
          {TABS.map((tab) => (
            <Link
              key={tab.status}
              href={loansHref(filters, { status: tab.status })}
              className={cn(
                "rounded-xl px-3 py-2 text-sm font-medium transition-all duration-200",
                filters.status === tab.status
                  ? "bg-indigo-500 text-white shadow-sm"
                  : "border border-slate-200 bg-white text-slate-500 hover:-translate-y-px hover:text-indigo-600",
              )}
            >
              {tab.label}
            </Link>
          ))}
        </div>

        <form action="/librarian/loans" className="flex flex-wrap items-center gap-2">
          {filters.status !== "all" ? <input type="hidden" name="status" value={filters.status} /> : null}
          <input
            name="search"
            defaultValue={filters.search}
            placeholder="Search member or title"
            className="h-10 min-w-56 flex-1 rounded-xl border border-slate-200 bg-white px-3 text-sm outline-none focus-visible:border-transparent focus-visible:ring-2 focus-visible:ring-indigo-500"
          />
          <Button type="submit" variant="outline" className="rounded-xl">
            Search
          </Button>
        </form>

        <div>
          {loans.length === 0 ? (
            <EmptyState variant="no-results" href="/librarian/loans" actionLabel="Show all loans" />
          ) : (
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Member</TableHead>
                  <TableHead>Item</TableHead>
                  <TableHead>Borrowed</TableHead>
                  <TableHead>Due</TableHead>
                  <TableHead>Status</TableHead>
                  <TableHead>Fine</TableHead>
                  <TableHead>Actions</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {loans.map((loan) => (
                  <LoanRow key={loan.id} loan={loan} now={now} />
                ))}
              </TableBody>
            </Table>
          )}
        </div>
      </section>
    </div>
  );
}

function LoanRow({ loan, now }: { loan: LoanSummary; now: Date }) {
  const open = loan.status === "ACTIVE" || loan.status === "OVERDUE";
  const overdue = loan.status === "OVERDUE" || now.getTime() > loan.dueDate.getTime();
  const fineLabel = open
    ? formatFine(calculateFineCents(loan.dueDate, now))
    : formatFineAmount(loan.fineAmount);

  return (
    <TableRow className={overdue ? "bg-red-50/60" : undefined}>
      <TableCell>
        <div className="grid">
          <span>{loan.user?.name ?? "Unknown member"}</span>
          <span className="text-xs text-muted-foreground">{loan.user?.email ?? ""}</span>
        </div>
      </TableCell>
      <TableCell>{loan.item.title}</TableCell>
      <TableCell>{formatDate(loan.borrowedAt)}</TableCell>
      <TableCell className={overdue ? "text-red-600" : undefined}>{formatDate(loan.dueDate)}</TableCell>
      <TableCell>
        <Badge variant={overdue ? "destructive" : loan.status === "ACTIVE" ? "default" : "secondary"}>
          {loan.status === "OVERDUE" ? "Overdue" : loan.status === "ACTIVE" ? "Active" : "Returned"}
        </Badge>
      </TableCell>
      <TableCell className={overdue ? "font-medium text-red-600" : undefined}>{fineLabel}</TableCell>
      <TableCell>
        {open ? (
          <ReturnConfirmDialog
            loanId={loan.id}
            itemTitle={loan.item.title}
            memberName={loan.user?.name ?? "Unknown member"}
            dueDate={loan.dueDate.toISOString()}
            overdue={overdue}
            fineLabel={fineLabel}
          />
        ) : null}
        {loan.status === "RETURNED" && !loan.finePaid && Number(loan.fineAmount) > 0 ? (
          <PayFineButton loanId={loan.id} />
        ) : null}
      </TableCell>
    </TableRow>
  );
}

function parseFilters(params: SearchParams): { status: LoanFilter; search: string } {
  const status = params.status;
  const allowed: LoanFilter[] = ["all", "open", "returned", "overdue"];
  return {
    status: allowed.includes(status as LoanFilter) ? (status as LoanFilter) : "all",
    search: params.search?.trim() ?? "",
  };
}

function loansHref(
  filters: { status: LoanFilter; search: string },
  overrides: Partial<{ status: LoanFilter; search: string }>,
) {
  const next = { ...filters, ...overrides };
  const params = new URLSearchParams();
  if (next.status !== "all") {
    params.set("status", next.status);
  }
  if (next.search) {
    params.set("search", next.search);
  }
  const query = params.toString();
  return query ? `/librarian/loans?${query}` : "/librarian/loans";
}
