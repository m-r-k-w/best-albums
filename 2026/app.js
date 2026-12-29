(function () {
  const dataEl = document.getElementById("albums-data");
  const albums = dataEl ? JSON.parse(dataEl.textContent) : [];

  function esc(str) {
    return String(str || "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function coverSrc(it) {
    return it.cover || "images/placeholder.jpg";
  }

  function padRank(n) {
    return String(n).padStart(2, "0");
  }

  function renderTop10() {
    const container = document.getElementById("top10-list");
    const items = albums.filter((a) => a.tier === "top10");
    container.innerHTML = items
      .map((it) => {
        const metaParts = [];
        if (it.release_date) metaParts.push(`<span>${esc(it.release_date)}</span>`);
        if (it.genre) metaParts.push(`<span class="genre-tag">${esc(it.genre)}</span>`);

        const artistBlock = it.artist_overview
          ? `<p class="review-block"><span class="review-label">Artist</span>${esc(it.artist_overview)}</p>`
          : "";
        const albumBlock = it.album_overview
          ? `<p class="review-block"><span class="review-label">Album</span>${esc(it.album_overview)}</p>`
          : "";
        const actions = [];
        if (it.key_track_url) {
          const label = it.key_track_title
            ? `▶ 代表曲『${esc(it.key_track_title)}』`
            : "▶ 代表曲を聴く (YouTube)";
          actions.push(
            `<a class="btn btn-primary" href="${esc(it.key_track_url)}" target="_blank" rel="noopener noreferrer">${label}</a>`
          );
        }
        if (it.ytm_url) {
          actions.push(
            `<a class="btn" href="${esc(it.ytm_url)}" target="_blank" rel="noopener noreferrer">YouTube Music</a>`
          );
        }
        if (it.note_url) {
          actions.push(
            `<a class="btn btn-subtle" href="${esc(it.note_url)}" target="_blank" rel="noopener noreferrer">note 個別記事 ↗</a>`
          );
        }

        return `
        <article class="top10-card" id="rank-${it.rank}">
          <div class="top10-cover-wrap">
            <img class="cover-square" src="${esc(coverSrc(it))}" alt="${esc(it.artist)} - ${esc(it.title)}" loading="${it.rank <= 2 ? "eager" : "lazy"}">
          </div>
          <div class="top10-body">
            <div class="top10-head-row">
              <span class="rank-badge">#${padRank(it.rank)}</span>
              <p class="top10-artist">${esc(it.artist)}</p>
            </div>
            <h3 class="top10-album">${esc(it.title)}</h3>
            <div class="album-meta-row">${metaParts.join("")}</div>
            ${artistBlock}
            ${albumBlock}
            <div class="action-row">${actions.join("")}</div>
          </div>
        </article>`;
      })
      .join("");
  }

  function renderTop30() {
    const container = document.getElementById("top30-grid");
    const items = albums.filter((a) => a.tier === "top30");
    container.innerHTML = items
      .map((it) => {
        const links = [];
        if (it.key_track_url) {
          const label = it.key_track_title
            ? `▶ ${esc(it.key_track_title)}`
            : "▶ YouTube";
          links.push(
            `<a class="mini-link" href="${esc(it.key_track_url)}" target="_blank" rel="noopener noreferrer">${label}</a>`
          );
        }
        if (it.ytm_url) {
          links.push(
            `<a class="mini-link" href="${esc(it.ytm_url)}" target="_blank" rel="noopener noreferrer">YTM ↗</a>`
          );
        }

        return `
        <article class="top30-card">
          <img class="cover-square" src="${esc(coverSrc(it))}" alt="${esc(it.artist)} - ${esc(it.title)}" loading="lazy">
          <div class="top30-info">
            <p class="top30-artist">${esc(it.artist)}</p>
            <h3 class="top30-title">${esc(it.title)}</h3>
            ${it.genre ? `<p class="top30-genre">${esc(it.genre)}</p>` : ""}
            ${it.short_blurb ? `<p class="top30-blurb">${esc(it.short_blurb)}</p>` : ""}
            <div class="top30-links">${links.join("")}</div>
          </div>
        </article>`;
      })
      .join("");
  }

  function artistInitial(artist) {
    const stripped = artist.replace(/^the\s+/i, "").trim();
    const ch = stripped.charAt(0).toUpperCase();
    return /^[A-Z]$/.test(ch) ? ch : "#";
  }

  function renderRest() {
    const allRest = albums.filter((a) => a.tier === "rest");
    const grid = document.getElementById("rest-grid");
    const searchInput = document.getElementById("rest-search");
    const alphaBar = document.getElementById("alpha-bar");

    const letters = ["ALL"];
    const present = new Set(allRest.map((it) => artistInitial(it.artist)));
    for (let c = 65; c <= 90; c++) {
      const ch = String.fromCharCode(c);
      if (present.has(ch)) letters.push(ch);
    }
    if (present.has("#")) letters.push("#");

    let activeLetter = "ALL";

    alphaBar.innerHTML = letters
      .map(
        (l) =>
          `<button type="button" class="alpha-btn${l === "ALL" ? " active" : ""}" data-letter="${l}">${l}</button>`
      )
      .join("");

    function draw() {
      const q = (searchInput.value || "").trim().toLowerCase();
      const filtered = allRest.filter((it) => {
        if (activeLetter !== "ALL" && artistInitial(it.artist) !== activeLetter) {
          return false;
        }
        if (q) {
          const hay = `${it.artist} ${it.title}`.toLowerCase();
          return hay.includes(q);
        }
        return true;
      });

      if (!filtered.length) {
        grid.innerHTML = `<p class="empty-state">該当するアルバムがありません。</p>`;
        return;
      }

      grid.innerHTML = filtered
        .map(
          (it) => `
          <figure class="rest-card">
            <img class="cover-square" src="${esc(coverSrc(it))}" alt="${esc(it.artist)} - ${esc(it.title)}" loading="lazy">
            <figcaption class="rest-caption">
              <p class="rest-artist">${esc(it.artist)}</p>
              <p class="rest-title">${esc(it.title)}</p>
            </figcaption>
          </figure>`
        )
        .join("");
    }

    alphaBar.addEventListener("click", (e) => {
      const btn = e.target.closest(".alpha-btn");
      if (!btn) return;
      activeLetter = btn.dataset.letter;
      alphaBar.querySelectorAll(".alpha-btn").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      draw();
    });

    searchInput.addEventListener("input", draw);
    draw();
  }

  renderTop10();
  renderTop30();
  renderRest();
})();
