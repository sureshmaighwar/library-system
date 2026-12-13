/**
 * Mappers between the Django payloads (snake_case) and the shapes the UI
 * uses (camelCase).
 *
 * Keeping the mapping in one place means a change in the API contract only
 * has to be reflected here.
 */

import type {
  ApiCategory,
  ApiItem,
  ApiLoan,
  ApiNotification,
  ApiReservation,
  ApiUser,
} from "@/lib/api";
import type {
  CatalogueItem,
  ItemRef,
  LoanSummary,
  NotificationSummary,
  ReservationSummary,
} from "@/types";

export function toItem(item: ApiItem): CatalogueItem {
  return {
    id: String(item.id),
    title: item.title,
    author: item.author,
    isbn: item.isbn,
    category: item.category || "Uncategorised",
    description: item.description,
    coverImage: item.cover_image || null,
    totalCopies: item.total_copies,
    availableCopies: item.available_copies,
    lowStockThreshold: item.low_stock_threshold,
    isAvailable: item.is_available,
    isLowStock: item.is_low_stock,
    copiesOnLoan: item.copies_on_loan,
  };
}

export function toCategory(category: ApiCategory) {
  return {
    id: String(category.id),
    name: category.name,
    slug: category.slug,
  };
}

export function toUser(user: ApiUser) {
  return {
    id: String(user.id),
    name: user.name || user.username,
    email: user.email,
    role: user.role,
  };
}

function toItemRef(item: ApiItem | null): ItemRef | null {
  if (!item) return null;
  return {
    id: String(item.id),
    title: item.title,
    author: item.author,
  };
}

export function toLoan(loan: ApiLoan): LoanSummary {
  return {
    id: String(loan.id),
    status: loan.status,
    borrowedAt: new Date(loan.borrowed_at),
    dueDate: new Date(loan.due_date),
    returnedAt: loan.returned_at ? new Date(loan.returned_at) : null,
    fineAmount: loan.fine_amount,
    finePaid: loan.fine_paid,
    renewed: loan.renewed,
    item: toItemRef(loan.item) ?? { id: "", title: "Unknown title", author: "" },
    user: loan.user ? toUser(loan.user) : undefined,
  };
}

export function toReservation(reservation: ApiReservation): ReservationSummary {
  return {
    id: String(reservation.id),
    position: reservation.position,
    status: reservation.status,
    createdAt: new Date(reservation.created_at),
    fulfilledAt: reservation.fulfilled_at
      ? new Date(reservation.fulfilled_at)
      : null,
    item: toItemRef(reservation.item),
  };
}

export function toNotification(
  notification: ApiNotification,
): NotificationSummary {
  return {
    id: String(notification.id),
    kind: notification.kind,
    title: notification.title,
    body: notification.body,
    isRead: notification.is_read,
    createdAt: new Date(notification.created_at),
  };
}
