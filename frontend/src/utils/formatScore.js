export function formatScore(score) {
  if (score === null || score === undefined || Number.isNaN(Number(score))) {
    return "0/100";
  }
  return `${Math.round(Number(score))}/100`;
}
