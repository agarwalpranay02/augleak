import { expect, it } from "vitest";
import examples from "../src/lib/audit-trees.json";

function bits(n: number) {
  let k = 0;
  for (; n; n &= n - 1) k++;
  return k;
}

for (const game of examples) {
  it("checks every one-error report on the " + game.common + "-case menu", () => {
    const truths = Array.from({ length: 256 }, (_, i) => i);
    const winners = game.variants.map(({ order }) => truths.map(u => {
      const scores = ["A", "B", "C"].map((_, j) =>
        game.rows.reduce((s, row, i) => s + ((u >> i) & 1) * Number(row[j]), 0));
      return order.split("").find(c => scores["ABC".indexOf(c)] === Math.max(...scores));
    }));
    const shared = truths.filter(u => winners.every(f => truths.every(v => bits(u ^ v) > 2 || f[u] === f[v])));
    expect(shared).toHaveLength(game.common);
    for (const u of shared) expect(winners[0][u]).toBe(winners[1][u]);
    for (const [id, policy] of game.variants.entries()) {
      const moves = policy.steps as Record<string, (string | number)[]>;
      let deepest = 0;
      for (const u of truths) for (let error = 0; error <= 8; error++) {
        const report = u ^ (error === 0 ? 0 : 1 << (error - 1));
        let word = "", mask = 0;
        while (moves[word][0]) {
          const index = Number(moves[word][0]) - 1;
          if (mask & (1 << index)) throw Error("Repeated query");
          mask |= 1 << index;
          word += (report >> index) & 1;
        }
        const labels = String(moves[word][1]);
        if (!labels.includes(winners[id][u]!) || (shared.includes(u) && labels.length !== 1)) {
          throw Error("Wrong or missing certificate");
        }
        deepest = Math.max(deepest, word.length);
      }
      expect(deepest).toBe(policy.tree);
    }
  });
}
