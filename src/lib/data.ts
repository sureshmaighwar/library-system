/**
 * The data the pages read.
 *
 * Each function is a thin, typed wrapper over the Django API. Server
 * components call these; the browser talks to the same API through the
 * pass-through route under ``/api``.
 */

import {
  apiGet,
  type ApiCategory,
  type ApiItem,
  type ApiLoan,
  type ApiNotification,
  type ApiOverdueLoan,
  type ApiPaginated,
  type ApiReservation,
  type ApiUser,
} from "@/lib/api";
import {
  toItem,
  toLoan,
  toNotification,
  toReservation,
  toUser,
} from "@/lib/mappers";
import type {
  CatalogueItem,
  LibrarianDashboard,
  LoanSummary,
  MemberDashboard,
  NotificationSummary,
  ReservationSummary,
} from "@/types";

export type CatalogueFilters = {
  search?: string;
  /** The category id, as Django filters on the id. */
  category?: string;
  available?: boolean;
  page?: number;
  pageSize?: number;
};

/** The catalogue page. */
export async function listCatalogue(
  filters: CatalogueFilters = {},
): Promise<{
  items: CatalogueItem[];
  total: number;
  page: number;
  pages: number;
  pageSize: number;
}> {
  const data = await apiGet<ApiPaginated<ApiItem>>("/api/items/", {
    search: filters.search,
    category: filters.category,
    available: filters.available ? "true" : undefined,
    page: filters.page,
    page_size: filters.pageSize,
  });

  return {
    items: data.results.map(toItem),
    total: data.count,
    page: data.page,
    pages: data.pages,
    pageSize: data.page_size,
  };
}

/** Every category, for the filter menu. */
export async function listCategories() {
  const data = await apiGet<ApiCategory[]>("/api/categories/");
  return data.map((category) => ({
    id: String(category.id),
    name: category.name,
    slug: category.slug,
  }));
}

/** One title. */
export async function getItem(id: string): Promise<CatalogueItem | null> {
  try {
    const data = await apiGet<ApiItem>(`/api/items/${id}/`);
    return toItem(data);
  } catch {
    return null;
  }
}

/** The signed in member's loans, split into open and returned. */
export async function listMyLoans(): Promise<{
  open: LoanSummary[];
  returned: LoanSummary[];
}> {
  const data = await apiGet<{ open: ApiLoan[]; returned: ApiLoan[] }>(
    "/api/loans/my/",
  );
  return {
    open: data.open.map(toLoan),
    returned: data.returned.map(toLoan),
  };
}

/** The signed in member's queue places. */
export async function listMyReservations(): Promise<ReservationSummary[]> {
  const data = await apiGet<ApiReservation[]>("/api/reservations/my/");
  return data.map(toReservation);
}

/** Every loan, for the librarian desk. */
export async function listAllLoans(
  filters: { status?: string; search?: string } = {},
): Promise<LoanSummary[]> {
  const data = await apiGet<ApiLoan[]>("/api/loans/all/", filters);
  return data.map(toLoan);
}

/** Overdue loans with the days late and the running fine. */
export async function listOverdueLoans(): Promise<
  (LoanSummary & { daysOverdue: number; currentFine: string })[]
> {
  const data = await apiGet<ApiOverdueLoan[]>("/api/loans/overdue/");
  return data.map((loan) => ({
    ...toLoan(loan),
    daysOverdue: loan.days_overdue,
    currentFine: loan.current_fine,
  }));
}

/** The librarian dashboard counters and activity feed. */
export async function getLibrarianDashboard(): Promise<LibrarianDashboard> {
  const data = await apiGet<{
    total_items: number;
    total_copies: number;
    copies_on_loan: number;
    overdue_loans_count: number;
    low_stock_items_count: number;
    total_unpaid_fines: string;
    open_reservations: number;
    low_stock_items: {
      id: number;
      title: string;
      author: string;
      available_copies: number;
      low_stock_threshold: number;
    }[];
    recent_activity: (ApiLoan & { activity: string })[];
  }>("/api/dashboard/");

  return {
    totalItems: data.total_items,
    totalCopies: data.total_copies,
    copiesOnLoan: data.copies_on_loan,
    overdueLoans: data.overdue_loans_count,
    totalUnpaidFines: data.total_unpaid_fines,
    openReservations: data.open_reservations,
    lowStockItems: data.low_stock_items.map((item) => ({
      id: String(item.id),
      title: item.title,
      author: item.author,
      availableCopies: item.available_copies,
      lowStockThreshold: item.low_stock_threshold,
    })),
    recentActivity: data.recent_activity.map((loan) => ({
      id: String(loan.id),
      type: loan.activity === "returned" ? "RETURN" : "BORROW",
      at: loan.borrowed_at,
      itemTitle: loan.item?.title ?? "Unknown title",
      memberName: loan.user?.name ?? loan.user?.username ?? "Unknown member",
    })),
  };
}

/** The member directory. */
export async function listMembers(filters: { search?: string; role?: string } = {}) {
  const data = await apiGet<ApiPaginated<ApiUser>>("/api/members/", filters);
  return {
    total: data.count,
    members: data.results.map(toUser),
  };
}

/** In-app notifications for the signed in user. */
export async function listNotifications(): Promise<{
  notifications: NotificationSummary[];
  unreadCount: number;
}> {
  const data = await apiGet<{
    results: ApiNotification[];
    unread_count: number;
  }>("/api/notifications/");
  return {
    notifications: data.results.map(toNotification),
    unreadCount: data.unread_count,
  };
}

/** The counters a member sees on their own dashboard. */
export async function getMemberDashboard(): Promise<MemberDashboard> {
  const [{ open, returned }, reservations, { unreadCount }] = await Promise.all([
    listMyLoans(),
    listMyReservations(),
    listNotifications(),
  ]);

  const overdue = open.filter((loan) => loan.status === "OVERDUE");
  const unpaid = open
    .filter((loan) => !loan.finePaid && Number(loan.fineAmount) > 0)
    .reduce((total, loan) => total + Number(loan.fineAmount), 0);

  const nextDue = [...open].sort(
    (a, b) => a.dueDate.getTime() - b.dueDate.getTime(),
  )[0];

  return {
    openLoans: open.length,
    overdueLoans: overdue.length,
    returnedLoans: returned.length,
    unpaidFines: unpaid.toFixed(2),
    activeReservations: reservations.filter(
      (reservation) => reservation.status === "OPEN",
    ).length,
    unreadNotifications: unreadCount,
    nextDue: nextDue ?? null,
  };
}
