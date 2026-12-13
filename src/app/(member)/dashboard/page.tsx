import type { Metadata } from "next";
import Link from "next/link";
import { connection } from "next/server";
import { Suspense } from "react";
import { AlertTriangle, Bell, BookOpen, CalendarClock, Layers } from "lucide-react";

import { EmptyState } from "@/components/features/EmptyState";
import { ListSkeleton } from "@/components/features/LoadingSkeleton";
import { buttonVariants } from "@/components/ui/button";
import { getMemberDashboard, listNotifications } from "@/lib/data";
import { formatFineAmount } from "@/lib/fines";
import { requireUser } from "@/lib/session";
import { cn, formatDate } from "@/lib/utils";

export const metadata: Metadata = { title: "Dashboard" };

export default function MemberDashboardPage() {
  return (
    <Suspense fallback={<ListSkeleton count={4} />}>
      <MemberDashboard />
    </Suspense>
  );
}

async function MemberDashboard() {
  await connection();
  const user = await requireUser("/dashboard");
  const [dashboard, { notifications }] = await Promise.all([
    getMemberDashboard(),
    listNotifications(),
  ]);

  const cards = [
    {
      label: "Books out",
      value: String(dashboard.openLoans),
      icon: BookOpen,
      tone: "bg-[#eef2ff] text-indigo-600",
    },
    {
      label: "Overdue",
      value: String(dashboard.overdueLoans),
      icon: AlertTriangle,
      tone: "bg-red-50 text-red-600",
    },
    {
      label: "Unpaid fines",
      value: formatFineAmount(dashboard.unpaidFines),
      icon: CalendarClock,
      tone: "bg-amber-50 text-amber-600",
    },
    {
      label: "In the queue",
      value: String(dashboard.activeReservations),
      icon: Layers,
      tone: "bg-sky-50 text-sky-600",
    },
  ];

  return (
    <div className="grid gap-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-semibold text-slate-900">
            Welcome back, {user.name ?? "member"}
          </h1>
          <p className="text-sm text-slate-500">Here is where your reading stands today.</p>
        </div>
        <Link href="/catalogue" className={cn(buttonVariants(), "rounded-xl")}>
          Browse the catalogue
        </Link>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {cards.map((card) => {
          const Icon = card.icon;
          return (
            <div key={card.label} className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
              <span className={cn("flex size-10 items-center justify-center rounded-xl", card.tone)}>
                <Icon className="size-5" />
              </span>
              <p className="mt-4 text-sm text-slate-500">{card.label}</p>
              <p className="mt-1 text-3xl font-semibold text-slate-900">{card.value}</p>
            </div>
          );
        })}
      </div>

      <div className="grid items-start gap-4 xl:grid-cols-2">
        <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
          <h2 className="text-lg font-semibold">Next due</h2>
          {dashboard.nextDue ? (
            <div className="mt-4 grid gap-2">
              <p className="font-medium text-slate-900">{dashboard.nextDue.item.title}</p>
              <p className="text-sm text-slate-500">{dashboard.nextDue.item.author}</p>
              <p className="text-sm text-slate-600">
                Due {formatDate(dashboard.nextDue.dueDate)}
              </p>
              <Link
                href="/my-loans"
                className={cn(buttonVariants({ variant: "outline", size: "sm" }), "mt-2 w-fit rounded-xl")}
              >
                See all loans
              </Link>
            </div>
          ) : (
            <p className="mt-3 text-sm text-slate-500">
              Nothing is due. Borrow something from the catalogue.
            </p>
          )}
        </section>

        <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
          <div className="flex items-center justify-between gap-3">
            <h2 className="text-lg font-semibold">Notifications</h2>
            {dashboard.unreadNotifications > 0 ? (
              <span className="inline-flex items-center gap-1 rounded-full bg-indigo-50 px-2.5 py-1 text-xs font-medium text-indigo-600">
                <Bell className="size-3" />
                {dashboard.unreadNotifications} unread
              </span>
            ) : null}
          </div>
          {notifications.length === 0 ? (
            <p className="mt-3 text-sm text-slate-500">Nothing new right now.</p>
          ) : (
            <ul className="mt-4 grid gap-3">
              {notifications.slice(0, 5).map((notification) => (
                <li
                  key={notification.id}
                  className={cn(
                    "rounded-xl border p-4",
                    notification.isRead
                      ? "border-slate-200"
                      : "border-indigo-100 bg-indigo-50/60",
                  )}
                >
                  <p className="text-sm font-medium text-slate-900">{notification.title}</p>
                  <p className="mt-1 text-sm text-slate-600">{notification.body}</p>
                  <p className="mt-1 text-xs text-slate-400">
                    {formatDate(notification.createdAt)}
                  </p>
                </li>
              ))}
            </ul>
          )}
        </section>
      </div>

      {dashboard.openLoans === 0 && dashboard.returnedLoans === 0 ? (
        <EmptyState
          variant="no-loans"
          title="You haven't borrowed any books yet"
          href="/catalogue"
          actionLabel="Browse the catalogue"
        />
      ) : null}
    </div>
  );
}
