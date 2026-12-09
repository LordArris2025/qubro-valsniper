import { describe, expect, it } from "vitest";
import type { Metric } from "../../src/api";
import { numberDetail, pct, playerLabel, refKey, signed, titleCase } from "../../src/lib/format";

const metric = (details: Metric["details"]): Metric => ({
  name: "OPR", value: 0.5, n: 10, confidence: "medium", evidence: [], details,
});

describe("format helpers", () => {
  it("formats percentages and signed values", () => {
    expect(pct(0.8)).toBe("80%");
    expect(pct(0.3333, 1)).toBe("33.3%");
    expect(pct(null)).toBe("n/a");
    expect(signed(0.333)).toBe("+0.33");
    expect(signed(-0.5)).toBe("-0.50");
    expect(signed(0)).toBe("0.00");
  });
  it("labels players by name or id and builds evidence keys", () => {
    expect(playerLabel({ player_id: "15059", name: null })).toBe("Player 15059");
    expect(playerLabel({ player_id: "15059", name: "Alpha" })).toBe("Alpha");
    expect(refKey({ series_id: "S1", game_number: 2, round_number: 7 })).toBe("S1/2/7");
    expect(titleCase("lotus")).toBe("Lotus");
  });
});

describe("pct", () => {
  it("handles undefined, zero, one and values above one", () => {
    expect(pct(undefined)).toBe("n/a");
    expect(pct(undefined, 2)).toBe("n/a");
    expect(pct(0)).toBe("0%");
    expect(pct(1)).toBe("100%");
    expect(pct(1.5)).toBe("150%");
  });
  it("rounds to the requested digits and keeps negatives", () => {
    expect(pct(0.256)).toBe("26%");
    expect(pct(0.256, 2)).toBe("25.60%");
    expect(pct(-0.25)).toBe("-25%");
  });
});

describe("signed", () => {
  it("handles undefined and a custom digit count", () => {
    expect(signed(undefined)).toBe("n/a");
    expect(signed(null, 3)).toBe("n/a");
    expect(signed(1.23456, 3)).toBe("+1.235");
    expect(signed(-1.23456, 1)).toBe("-1.2");
    expect(signed(2, 0)).toBe("+2");
  });
  it("shows no plus sign for zero or values that round to zero from below", () => {
    expect(signed(0, 0)).toBe("0");
    expect(signed(-0)).toBe("0.00");
  });
});

describe("playerLabel", () => {
  it("falls back to the id only for a null name", () => {
    expect(playerLabel({ player_id: "7", name: null })).toBe("Player 7");
    expect(playerLabel({ player_id: "7", name: "Zed" })).toBe("Zed");
    expect(playerLabel({ player_id: "7", name: "" })).toBe(""); // `??` keeps an empty string
  });
});

describe("refKey", () => {
  it("joins series, game and round with slashes, in that order", () => {
    expect(refKey({ series_id: "abc-123", game_number: 1, round_number: 24 })).toBe("abc-123/1/24");
    expect(refKey({ series_id: "S", game_number: 0, round_number: 0 })).toBe("S/0/0");
  });
  it("gives different keys for swapped game and round numbers", () => {
    const a = refKey({ series_id: "S", game_number: 1, round_number: 2 });
    const b = refKey({ series_id: "S", game_number: 2, round_number: 1 });
    expect(a).not.toBe(b);
  });
});

describe("numberDetail", () => {
  it("returns numeric details, including zero and negatives", () => {
    const m = metric({ share: 0.4, zero: 0, neg: -2 });
    expect(numberDetail(m, "share")).toBe(0.4);
    expect(numberDetail(m, "zero")).toBe(0);
    expect(numberDetail(m, "neg")).toBe(-2);
  });
  it("returns null for a missing key", () => {
    expect(numberDetail(metric({ share: 0.4 }), "absent")).toBeNull();
    expect(numberDetail(metric({}), "share")).toBeNull();
  });
  it("returns null for non-number values", () => {
    const m = metric({ s: "0.4", b: true, n: null });
    expect(numberDetail(m, "s")).toBeNull();
    expect(numberDetail(m, "b")).toBeNull();
    expect(numberDetail(m, "n")).toBeNull();
  });
});
