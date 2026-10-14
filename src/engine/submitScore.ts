// submitScore.ts — Submit a player's score to the scores table.
//
// Anti-duplicate: a given (game, player) pair is submitted at most once per
// page lifecycle. The guard is keyed by game+player, so playing a different
// game (or signing in as a different player) still submits normally. It resets
// on page reload.

import { supabase } from "@/integrations/supabase/client";

/** Keys already submitted this page lifecycle, as `${gameId}:${playerId}`. */
const submitted = new Set<string>();

/**
 * Submit a score for a game. A (gameId, playerId) pair is only submitted once
 * per page lifecycle; subsequent calls for the same pair are ignored.
 */
export async function submitScore(
  gameId: string,
  playerId: string,
  score: number
): Promise<boolean> {
  // Both columns are NOT NULL — never fire a doomed insert for missing ids.
  if (!gameId || !playerId) {
    console.warn("[submitScore] Missing gameId/playerId — skipping", { gameId, playerId });
    return false;
  }

  const key = `${gameId}:${playerId}`;
  if (submitted.has(key)) {
    console.log("[submitScore] Score already submitted for this game — skipping");
    return false;
  }

  const { error } = await supabase.from("scores").insert({
    game_id: gameId,
    player_id: playerId,
    score,
  });

  if (error) {
    console.error("[submitScore] Failed:", error.message);
    return false;
  }

  submitted.add(key);
  console.log(`[submitScore] Submitted score ${score} for game ${gameId}`);
  return true;
}

/**
 * Reset the anti-duplicate guard. Pass a game+player to clear just that pair,
 * or omit both to clear every pair (call on a new game session).
 */
export function resetSubmitScore(gameId?: string, playerId?: string): void {
  if (gameId && playerId) submitted.delete(`${gameId}:${playerId}`);
  else submitted.clear();
}
