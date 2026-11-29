/* TrueCFB: the How it works page. The one-game calculator and the worked example. */
(() => {
  const {$, load, loadSched, bonus} = TC;
  let D = null, venue = 0;

  // Every game, bowls and playoff games included: win/loss + strength + margin + venue, no limit (since 2026.4).
  function gameRating(m, win, opp){
    const S = D.settings, f = D.F[Math.min(m, D.F.length - 1)], w = S.win[0] + (S.win[1] - S.win[0]) * f;
    return (win ? w : 100 - w) + venue * S.venue + S.b * (opp - 50);
  }
  function renderCurve(){
    const opp = +$("opp").value;
    // The axis runs 0 to 100, stretched in steps of 25 when a line goes past either end.
    const vals = [gameRating(49, true, opp), gameRating(49, false, opp)];
    const top = Math.max(100, Math.ceil(Math.max(...vals) / 25) * 25), low = Math.min(0, Math.floor(Math.min(...vals) / 25) * 25);
    const ticks = []; for(let v = low; v <= top; v += 25) ticks.push(v);
    $("opp-v").textContent = opp; $("opp-b").textContent = bonus(D, opp);
    const L = 34, R = 388, T = 12, Bm = 222, X = m => L + (m - 1) / 48 * (R - L), Y = v => Bm - (v - low) / (top - low) * (Bm - T);
    let s = "";
    ticks.forEach(v => { s += '<line class="grid" x1="' + L + '" x2="' + R + '" y1="' + Y(v) + '" y2="' + Y(v) + '"/><text class="axis" x="' + (L - 8) + '" y="' + (Y(v) + 4) + '" text-anchor="end">' + String(v).replace("-", "−") + "</text>"; });
    [1, 7, 14, 21, 28, 35, 42, 49].forEach(m => { s += '<text class="axis" x="' + X(m) + '" y="' + (Bm + 18) + '" text-anchor="middle">' + m + "</text>"; });
    s += '<text class="axis" x="' + ((L + R) / 2) + '" y="' + (Bm + 36) + '" text-anchor="middle">Final margin (points)</text>';
    const pts = win => Array.from({length: 49}, (_, i) => X(i + 1).toFixed(1) + "," + Y(gameRating(i + 1, win, opp)).toFixed(1)).join(" ");
    const yw = Y(gameRating(49, true, opp)), yl = Y(gameRating(49, false, opp));
    s += '<polyline class="lw" points="' + pts(true) + '"/><polyline class="ll" points="' + pts(false) + '"/>';
    s += '<text class="tw" x="' + (R - 4) + '" y="' + (yw < 30 ? yw + 18 : yw - 8) + '" text-anchor="end">Winner</text><text class="tl" x="' + (R - 4) + '" y="' + (yl > 200 ? yl - 8 : yl + 18) + '" text-anchor="end">Loser</text>';
    $("curve").innerHTML = s;
    $("quick").innerHTML = [["Win by 21", gameRating(21, true, opp)], ["Win by 1", gameRating(1, true, opp)], ["Lose by 1", gameRating(1, false, opp)], ["Lose by 21", gameRating(21, false, opp)]]
      .map(q => "<div><b>" + q[1].toFixed(0).replace("-", "−") + "</b><span>" + q[0] + "</span></div>").join("");
  }

  // The worked example uses a real game, so its numbers follow the opponent's rating.
  function example(){
    loadSched("2026").then(all => {
      const g = ((all.games || {}).Utah || []).find(x => x[1] === "BYU" && x[3] === 28 && x[4] === 20);
      if(!g) return;
      const b = Math.round((g[7] - 50) * 10) / 10;
      $("ex-opp").textContent = g[7].toFixed(1);
      $("ex-bonus").textContent = (b < 0 ? "−" : "+") + Math.abs(b).toFixed(1);
      $("ex-gr").textContent = g[6].toFixed(1);
    }).catch(() => {});
  }

  load().then(d => {
    D = d; renderCurve(); example();
    $("opp").addEventListener("input", renderCurve);
    document.querySelectorAll("#ven button").forEach(b => b.addEventListener("click", () => {
      venue = +b.dataset.v;
      document.querySelectorAll("#ven button").forEach(x => x.setAttribute("aria-pressed", x === b));
      renderCurve();
    }));
  }).catch(() => { $("quick").innerHTML = '<p class="note">The chart data did not load. Reload the page to try again.</p>'; });
})();
