import { describe, expect, it } from "vitest";

import type { ApiItem, ApiLoan, ApiReservation, ApiUser } from "@/lib/api";
import { toItem, toLoan, toNotification, toReservation, toUser } from "@/lib/mappers";

const user: ApiUser = {
  id: 7,
  username: "ada",
  name: "Ada Lovelace",
  email: "ada@lib.com",
  role: "MEMBER",
  open_loans: 1,
};

const item: ApiItem = {
  id: 3,
  title: "Dune",
  author: "Frank Herbert",
  isbn: "9780441013593",
  description: "A desert planet.",
  cover_image: "https://example.test/dune.jpg",
  total_copies: 4,
  available_copies: 2,
  low_stock_threshold: 2,
  is_available: true,
  is_low_stock: true,
  copies_on_loan: 2,
  category: "Science Fiction",
};

const loan: ApiLoan = {
  id: 11,
  borrowed_at: "2026-03-01T10:00:00Z",
  due_date: "2026-03-15T10:00:00Z",
  returned_at: null,
  fine_amount: "0.00",
  fine_paid: false,
  renewed: false,
  status: "ACTIVE",
  is_overdue: false,
  has_unpaid_fine: false,
  item,
  user,
};

describe("toItem", () => {
  it("turns the snake_case payload into the camelCase shape", () => {
    expect(toItem(item)).toEqual({
      id: "3",
      title: "Dune",
      author: "Frank Herbert",
      isbn: "9780441013593",
      category: "Science Fiction",
      description: "A desert planet.",
      coverImage: "https://example.test/dune.jpg",
      totalCopies: 4,
      availableCopies: 2,
      lowStockThreshold: 2,
      isAvailable: true,
      isLowStock: true,
      copiesOnLoan: 2,
    });
  });

  it("falls back to a placeholder when the category is missing", () => {
    expect(toItem({ ...item, category: "" }).category).toBe("Uncategorised");
  });

  it("turns an empty cover image into null", () => {
    expect(toItem({ ...item, cover_image: "" }).coverImage).toBeNull();
  });
});

describe("toUser", () => {
  it("falls back to the username when there is no display name", () => {
    expect(toUser({ ...user, name: "" }).name).toBe("ada");
  });
});

describe("toLoan", () => {
  it("parses the dates and keeps the fine as a string", () => {
    const mapped = toLoan(loan);
    expect(mapped.borrowedAt).toBeInstanceOf(Date);
    expect(mapped.dueDate.toISOString()).toBe("2026-03-15T10:00:00.000Z");
    expect(mapped.returnedAt).toBeNull();
    expect(mapped.fineAmount).toBe("0.00");
    expect(mapped.item.title).toBe("Dune");
    expect(mapped.user?.name).toBe("Ada Lovelace");
  });
});

describe("toReservation", () => {
  it("keeps the queue position and the status", () => {
    const reservation: ApiReservation = {
      id: 5,
      position: 2,
      status: "OPEN",
      created_at: "2026-03-02T09:00:00Z",
      fulfilled_at: null,
      item,
      user,
    };

    const mapped = toReservation(reservation);
    expect(mapped.position).toBe(2);
    expect(mapped.status).toBe("OPEN");
    expect(mapped.item?.title).toBe("Dune");
  });
});

describe("toNotification", () => {
  it("maps the read flag", () => {
    const mapped = toNotification({
      id: 2,
      kind: "RESERVATION_READY",
      title: "Dune is ready for you",
      body: "Borrow it from the catalogue.",
      is_read: false,
      created_at: "2026-03-03T08:00:00Z",
    });

    expect(mapped.isRead).toBe(false);
    expect(mapped.kind).toBe("RESERVATION_READY");
  });
});
