// Simple random sample without replacement. Find the first sample with P(miss) <= 1/20.
function plan(total, mismatches, checks) {
  if (![total, mismatches, checks].every(n => Number.isInteger(n) && n >= 1)
      || total > 1_000_000 || mismatches > total || checks > total) {
    throw new RangeError('Use a batch of 1 to 1,000,000 and whole counts from 1 to the batch size.');
  }

  // C(N-M,k)/C(N,k) = C(N-k,M)/C(N,M). Take the shorter product.
  function miss(k) {
    if (k > total - mismatches) return 0;
    const count = Math.min(k, mismatches);
    const excluded = Math.max(k, mismatches);
    let p = 1;
    for (let i = 0; i < count; i++) {
      p *= (total - excluded - i) / (total - i);
      if (p === 0) break;
    }
    return p;
  }

  function enough(k) {
    const p = miss(k);
    if (Math.abs(p - 0.05) > 1e-12) return p < 0.05;
    // Compare the exact counts at the boundary so a tie always qualifies.
    let numerator = 20n, denominator = 1n;
    for (let i = 0; i < Math.min(k, mismatches); i++) {
      numerator *= BigInt(total - Math.max(k, mismatches) - i);
      denominator *= BigInt(total - i);
    }
    return numerator <= denominator;
  }

  let low = 1, high = total - mismatches + 1;
  while (low < high) {
    const mid = Math.floor((low + high) / 2);
    if (enough(mid)) high = mid;
    else low = mid + 1;
  }
  return { miss: miss(checks), minimum: low };
}
