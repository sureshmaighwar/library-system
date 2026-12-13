/** @vitest-environment jsdom */

import { describe, expect, it } from "vitest";

import { errorMessage, readCookie } from "@/lib/client";

describe("readCookie", () => {
  it("reads a cookie the page already holds", () => {
    document.cookie = "csrftoken=abc123";
    expect(readCookie("csrftoken")).toBe("abc123");
  });

  it("returns null when the cookie is not there", () => {
    expect(readCookie("missing")).toBeNull();
  });
});

describe("errorMessage", () => {
  it("uses the message the API produced", () => {
    expect(errorMessage({ error: "No copies of this title are available right now." })).toBe(
      "No copies of this title are available right now.",
    );
  });

  it("falls back to a friendly message for anything else", () => {
    expect(errorMessage(new Error("boom"))).toBe("Something went wrong. Please try again.");
    expect(errorMessage(undefined)).toBe("Something went wrong. Please try again.");
  });
});
