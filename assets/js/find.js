/* 새농민 회원 찾기 — 브라우저 안에서 바로 검색 (데이터: content/members/members.js)
   내 컴퓨터에 members_full.js 가 있으면 실명·연락처 전체 버전으로 보여줍니다. */
(function () {
  const full = window.SN_MEMBERS_FULL;
  const DATA = full || window.SN_MEMBERS || [];
  const PER = 12;
  const $ = (s) => document.querySelector(s);
  const form = $('.sn-filter'), list = $('#sn-member-list'), total = $('#sn-member-total'), paging = $('#sn-member-paging');
  if (!form || !list) return;

  const CROP = {
    '식량작물(벼·보리 등)': /벼|쌀|수도작|보리|밀|콩|옥수수|감자|고구마|식량/,
    '과수': /과수|사과|배|감귤|귤|포도|복숭아|감|자두|매실|키위|블루베리|한라봉|과원/,
    '채소': /채소|배추|무|고추|오이|토마토|딸기|수박|참외|호박|파|마늘|양파|상추|시설/,
    '특용작물': /특용|인삼|버섯|약초|녹차|차|참깨|들깨|더덕/,
    '화훼': /화훼|꽃|국화|장미|난/,
    '축산': /축산|한우|젖소|낙농|돼지|양돈|닭|양계|오리|염소|말|양봉|벌/,
  };
  const esc = (s) => String(s || '').replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  const yearOf = (y) => { const m = String(y || '').match(/(\d{2,4})/); if (!m) return 0; let n = +m[1]; return n < 100 ? (n > 50 ? 1900 + n : 2000 + n) : n; };

  let page = 1;
  function filtered() {
    const region = $('#m-region').value, crop = $('#m-crop').value, year = $('#m-year').value;
    const q = $('#m-keyword').value.trim().replace(/\s+/g, '');
    let rows = DATA.filter((m) => {
      if (region !== '전체' && !(m.sido || '').startsWith(region)) return false;
      if (crop !== '전체') { const re = CROP[crop]; const t = (m.crop || '') + (m.farm || ''); if (re ? !re.test(t) : Object.values(CROP).some((r) => r.test(t))) return false; }
      if (year !== '전체') { const y = yearOf(m.year); if (year === '2022년 이전' ? !(y && y <= 2022) : y !== parseInt(year)) return false; }
      if (q) { const hay = [m.name, m.spouse, m.farm, m.coop, m.role, m.crop, m.gugun].join('').replace(/\s+/g, ''); if (!hay.includes(q)) return false; }
      return true;
    });
    const sort = $('#m-sort').value;
    if (sort === '이름순') rows = rows.slice().sort((a, b) => a.name.localeCompare(b.name, 'ko'));
    else if (sort === '지역순') rows = rows.slice().sort((a, b) => (a.sido + a.gugun).localeCompare(b.sido + b.gugun, 'ko'));
    return rows;
  }

  function card(m, i) {
    const img = m.photo ? `<div class="sn-member__img sn-member__img--photo"><img src="${esc(m.photo)}" alt="${esc(m.name)} 사진" loading="lazy"></div>`
                        : `<div class="sn-member__img sn-ph sn-ph--${(i % 4) + 1}" role="img" aria-label="사진 없음"></div>`;
    const badge = m.role ? `<span class="krds-badge ${m.public ? 'bg-light-primary' : 'bg-light-success'}">${esc(m.role)}</span>` : '';
    const ym = m.year ? `<span class="sn-member__ym">${esc(m.year)} 수상</span>` : '';
    const info = [['지역', [m.sido, m.gugun].filter(Boolean).join(' ')], ['농·축협', m.coop], ['농장', m.farm], ['주작목', m.crop], ['주소', m.addr], ['연락처', m.tel]]
      .filter((x) => x[1]).map((x) => `<div><dt>${x[0]}</dt><dd>${esc(x[1])}</dd></div>`).join('');
    const spouse = m.spouse ? ` <span>· ${esc(m.spouse)}</span>` : '';
    return `<li class="sn-member">${img}<div class="sn-member__body"><div class="sn-member__badges">${badge}${ym}</div>
      <p class="sn-member__name">${esc(m.name)}${spouse}</p><dl class="sn-member__info">${info}</dl></div></li>`;
  }

  function render() {
    const rows = filtered(), pages = Math.max(1, Math.ceil(rows.length / PER));
    page = Math.min(page, pages);
    total.innerHTML = `검색 결과 <strong>${rows.length.toLocaleString()}</strong>명`;
    list.innerHTML = rows.slice((page - 1) * PER, page * PER).map(card).join('') || '<li class="sn-member-empty">조건에 맞는 새농민이 없어요. 검색어나 지역을 바꿔 보세요.</li>';
    const nums = []; const from = Math.max(1, page - 2), to = Math.min(pages, from + 4);
    for (let p = from; p <= to; p++) nums.push(`<a class="page-link${p === page ? ' active' : ''}" href="#" data-p="${p}"${p === page ? ' aria-current="page"' : ''}>${p}</a>`);
    paging.innerHTML = `<a class="page-navi prev${page === 1 ? ' disabled' : ''}" href="#" data-p="${page - 1}">이전</a><div class="page-links">${nums.join('')}</div><a class="page-navi next${page === pages ? ' disabled' : ''}" href="#" data-p="${page + 1}">다음</a>`;
  }

  form.addEventListener('submit', (e) => { e.preventDefault(); page = 1; render(); });
  form.addEventListener('reset', () => setTimeout(() => { page = 1; render(); }));
  ['#m-region', '#m-crop', '#m-year', '#m-sort'].forEach((s) => $(s).addEventListener('change', () => { page = 1; render(); }));
  paging.addEventListener('click', (e) => { const a = e.target.closest('[data-p]'); if (!a) return; e.preventDefault(); const p = +a.dataset.p; if (p >= 1) { page = p; render(); list.scrollIntoView({ behavior: 'smooth', block: 'start' }); } });

  const params = new URLSearchParams(location.search);   // 메인 화면 '새농민 찾기'에서 넘어온 검색어
  if (params.get('q')) $('#m-keyword').value = params.get('q');
  if (params.get('region') && params.get('region') !== '전체') $('#m-region').value = params.get('region');
  const note = document.querySelector('.sn-privacy-note');
  if (full && note) note.textContent = '※ 발표용 전체 버전입니다. 실명과 연락처가 보이므로 이 화면은 외부에 공유하지 마세요.';
  render();
})();
