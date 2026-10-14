// submitScore.test.ts — anti-duplicate + missing-id guard for the engine's
// score submission. The Supabase client is mocked so no network is touched.
import { describe, it, expect, vi, beforeEach } from "vitest";

const { insert } = vi.hoisted(() => ({ insert: vi.fn() }));

vi.mock("@/integrations/supabase/client", () => ({
  supabase: { from: () => ({ insert }) },
}));

import { submitScore, resetSubmitScore } from "@/engine/submitScore";

describe("submitScore", () => {
  beforeEach(() => {
    insert.mockReset();
    resetSubmitScore();
  });

  it("skips when gameId/playerId are missing", async () => {
    expect(await submitScore("", "", 10)).toBe(false);
    expect(await submitScore("g1", "", 10)).toBe(false);
    expect(insert).not.toHaveBeenCalled();
  });

  it("inserts a valid score", async () => {
    insert.mockResolvedValue({ error: null });
    expect(await submitScore("g1", "p1", 5)).toBe(true);
    expect(insert).toHaveBeenCalledWith({ game_id: "g1", player_id: "p1", score: 5 });
  });

  it("skips duplicates for the same game + player", async () => {
    insert.mockResolvedValue({ error: null });
    expect(await submitScore("g1", "p1", 5)).toBe(true);
    expect(await submitScore("g1", "p1", 9)).toBe(false);
    expect(insert).toHaveBeenCalledTimes(1);
  });

  it("still submits for a different game in the same session", async () => {
    insert.mockResolvedValue({ error: null });
    await submitScore("g1", "p1", 5);
    expect(await submitScore("g2", "p1", 5)).toBe(true);
    expect(insert).toHaveBeenCalledTimes(2);
  });

  it("does not mark a pair submitted when the insert errors", async () => {
    insert.mockResolvedValueOnce({ error: { message: "boom" } });
    expect(await submitScore("g1", "p1", 5)).toBe(false);
    insert.mockResolvedValueOnce({ error: null });
    expect(await submitScore("g1", "p1", 5)).toBe(true);
  });

  it("resetSubmitScore clears a single pair", async () => {
    insert.mockResolvedValue({ error: null });
    await submitScore("g1", "p1", 5);
    resetSubmitScore("g1", "p1");
    expect(await submitScore("g1", "p1", 5)).toBe(true);
  });
});
