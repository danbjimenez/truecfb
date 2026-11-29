/* TrueCFB: the Projected CFP Bracket page, drawn from /bracket.json (written by src/build_bracket.py). */
(() => {
  const {$, esc, teamLink, teamHref} = TC;
  // Pairs top to bottom: the 1/4 half, then the 2/3 half. In each pair the visitor (lower seed) is on top.
  const PAIRS = [[5, 12], [8, 9], [6, 11], [7, 10]], BYE = {"5-12": 4, "8-9": 1, "6-11": 3, "7-10": 2};

  function bar(B, t, seeded){
    const sub = t.wins + "-" + t.losses + " · " + (seeded ? esc(t.tag) + (t.rank !== t.seed ? " · TrueCFB #" + t.rank : "") : "TrueCFB #" + t.rank);
    return '<a class="bk-bar" href="' + teamHref(t.team) + '" style="background:' + (B.bars[t.team] || "#3c5a4a") + '">' +
      '<span class="bk-logo"><img src="/logos/' + B.slugs[t.team] + '.png" alt="" width="26" height="26" loading="lazy" onerror="this.remove()"></span>' +
      '<span class="bk-name">' + esc(t.team) + "<small>" + sub + "</small></span>" +
      '<span class="bk-rt">' + t.rating.toFixed(1) + "</span></a>";
  }
  function row(B, t){
    return '<div class="bk-row"><span class="bk-seed">' + t.seed + "</span>" + bar(B, t, true) + "</div>";
  }

  fetch("/bracket.json").then(r => { if(!r.ok) throw new Error(r.status); return r.json(); }).then(B => {
    if(!B.available){ $("b-none").hidden = false; $("b-status").textContent = B.season + " season"; return; }
    const s = {};
    B.teams.forEach(t => { s[t.seed] = t; });
    const point = B.point.charAt(0).toLowerCase() + B.point.slice(1);
    $("b-status").textContent = B.season + " season · games " + point + (B.projected.length ? " · title games projected" : "");

    $("b-groups").innerHTML = PAIRS.map(([hi, lo]) => {
      const bye = s[BYE[hi + "-" + lo]];
      return '<div class="bk-group">' +
        '<div class="bk-col">' + row(B, s[lo]) + row(B, s[hi]) + "</div>" +
        '<div class="bk-wire" aria-hidden="true"></div>' +
        '<div class="bk-col bk-qf"><div class="bk-row"><span class="bk-seed"></span><div class="bk-slot">Winner of ' + hi + "-" + lo + "</div></div>" + row(B, bye) +
        '<p class="bk-then">Winner plays #' + bye.seed + " " + esc(bye.team) + " in the quarterfinals</p></div>" +
        "</div>";
    }).join("");
    $("b-out").innerHTML = B.first_out.length ? '<span class="bk-outlab">First two out</span><div class="bk-outbars">' +
      B.first_out.map(t => bar(B, t, false)).join("") + "</div>" : "";
    $("b-box").hidden = false;

    // The field, seed by seed: on a phone the bars keep only the name, so record and how each team got in are here.
    $("b-field").innerHTML = B.teams.map(t => '<tr><td class="rk">' + t.seed + "</td><td>" + teamLink(t.team) + '<span class="rec">' + t.wins + "-" + t.losses +
      "</span></td><td>" + esc(t.tag) + "</td><td>" + t.rank + '</td><td class="rt">' + t.rating.toFixed(1) + "</td></tr>").join("") +
      B.first_out.map((t, i) => '<tr class="out"><td class="rk"></td><td>' + teamLink(t.team) + '<span class="rec">' + t.wins + "-" + t.losses +
        "</span></td><td>" + (i ? "Second" : "First") + " team out</td><td>" + t.rank + '</td><td class="rt">' + t.rating.toFixed(1) + "</td></tr>").join("");
    $("b-field-box").hidden = false;

    if(B.projected.length){
      $("b-proj").hidden = false;
      $("b-proj-note").textContent = "Each conference title game not yet played is projected as a win for the team ranked higher in TrueCFB going in, by the betting spread rounded up to a whole point (a 1-point win where no line is posted). TrueCFB's own formula is then re-run with those results added, and the field, seeds, records and Team Ratings above come from that projection. Spreads are used only here, never in a published rating.";
      $("b-proj-rows").innerHTML = B.projected.map(p => "<tr><td>" + esc(p.conf) + "</td><td>" + teamLink(p.winner) + " over " + teamLink(p.loser) + " by " + p.margin +
        "</td><td>" + (p.spread == null ? "no line" : p.spread.toFixed(1)) + "</td></tr>").join("");
    }
  }).catch(() => {
    $("b-none").hidden = false;
    $("b-none").textContent = "The bracket did not load. Reload the page to try again.";
  });
})();
