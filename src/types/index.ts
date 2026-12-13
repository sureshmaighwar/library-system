/**
 * The shapes the UI works with.
 *
 * The API speaks snake_case; the mappers in `src/lib/mappers.ts` turn those
 * payloads into the camelCase types below, so a component never has to know
 * that the backend is Django.
 */

export type Role = "MEMBER" | "LIBRARIAN";

export type LoanStatus = "ACTIVE" | "RETURNED" | "OVERDUE";

export type SessionUser = {
  id: string;
  name?: string | null;
  email?: string | null;
  role: Role;
};

/** A catalogue title as the UI sees it. */
export type CatalogueItem = {
  id: string;
  title: string;
  author: string;
  isbn: string;
  category: string;
  description: string | null;
  coverImage: string | null;
  totalCopies: number;
  availableCopies: number;
  lowStockThreshold: number;
  isAvailable: boolean;
  isLowStock: boolean;
  copiesOnLoan: number;
};

/** A short reference to a title, used inside loans and reservations. */
export type ItemRef = {
  id: string;
  title: string;
  author: string;
};

export type LoanSummary = {
  id: string;
  status: LoanStatus;
  borrowedAt: Date;
  dueDate: Date;
  returnedAt: Date | null;
  /** The saved fine, as a dollar string such as `"3.50"`. */
  fineAmount: string;
  finePaid: boolean;
  renewed: boolean;
  item: ItemRef;
  user?: {
    id: string;
    name: string;
    email: string;
    role: Role;
  };
};

export type ReservationSummary = {
  id: string;
  position: number;
  status: "OPEN" | "FULFILLED" | "CANCELLED";
  createdAt: Date;
  fulfilledAt: Date | null;
  item: ItemRef | null;
};

export type NotificationSummary = {
  id: string;
  kind: string;
  title: string;
  body: string;
  isRead: boolean;
  createdAt: Date;
};

/** A title that has run low on the shelf. */
export type LowStockItem = {
  id: string;
  title: string;
  author: string;
  availableCopies: number;
  lowStockThreshold: number;
};

/** The counters shown on the librarian dashboard. */
export type LibrarianDashboard = {
  totalItems: number;
  totalCopies: number;
  copiesOnLoan: number;
  overdueLoans: number;
  totalUnpaidFines: string;
  openReservations: number;
  lowStockItems: LowStockItem[];
  recentActivity: {
    id: string;
    type: "BORROW" | "RETURN";
    at: string;
    itemTitle: string;
    memberName: string;
  }[];
};

/** What a member sees on their own dashboard. */
export type MemberDashboard = {
  openLoans: number;
  overdueLoans: number;
  returnedLoans: number;
  unpaidFines: string;
  activeReservations: number;
  unreadNotifications: number;
  nextDue: LoanSummary | null;
};
