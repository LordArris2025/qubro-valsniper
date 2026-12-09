import { describe, expect, it } from "vitest";
import { pct, playerLabel, refKey, signed, titleCase } from "../../src/lib/format";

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
