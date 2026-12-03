"""기존 누리집에서 내려받은 실제 게시물(../saenongmin-migration/data)을 시안에 넣습니다.

- 사진·첨부파일: content/<게시판>/ 로 복사
- 글 상세 화면: src/pages/<접두어>-<번호>.html 생성 + tools/generated_pages.json 에 등록 (build.py가 읽음)
- 목록 화면: news.html(공지), activity.html(활동소식), forms.html(서식), index.html(메인 소식) 의 예시 목록을 실제 글로 교체
사용: python tools/make_real_posts.py  →  python tools/build.py
"""
import html, json, pathlib, re, shutil

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = ROOT.parent / "saenongmin-migration" / "data"
PAGES = ROOT / "src" / "pages"
CONTENT = ROOT / "content"
SITE = "한국새농민중앙회"

def load(board):
    p = DATA / board / "posts.json"
    return json.loads(p.read_text(encoding="utf-8"))["posts"] if p.exists() else []

def esc(s): return html.escape(s or "", quote=True)
def d10(s): return (s or "")[:10]
def dot(s): return d10(s).replace("-", ".")

def file_badges(files):
    out = []
    for ext in sorted({f["name"].rsplit(".", 1)[-1].lower() for f in files if "." in f["name"]}):
        label = {"hwp": "HWP", "hwpx": "HWP", "pdf": "PDF", "jpg": "JPG", "jpeg": "JPG", "png": "PNG", "zip": "ZIP", "xlsx": "XLS", "xls": "XLS", "doc": "DOC", "docx": "DOC"}.get(ext, ext.upper()[:4])
        cls = "hwp" if label == "HWP" else "pdf" if label == "PDF" else "etc"
        out.append(f'<span class="sn-file {cls}">{label}</span>')
    return " ".join(out) or '<span class="sn-none" aria-label="첨부 없음">-</span>'

def size(n): return f"{n/1024/1024:.1f}MB" if n > 1024 * 1024 else f"{max(1, n//1024)}KB"

def split_tag(title):
    m = re.match(r"\s*\[([^\]]{1,10})\]\s*(.*)", title)
    return (m.group(1), m.group(2)) if m else ("", title)

def clean_body(body, board):
    body = re.sub(r"src=([\"'])images/", lambda m: "src=" + m.group(1) + "content/" + board + "/images/", body)
    body = re.sub(r'href="/file/[^"]*"', 'href="#" title="원본 누리집 파일"', body)   # 원본 서버 링크는 시안에서 끊어둠
    body = re.sub(r'<img ', '<img loading="lazy" ', body)
    return body

# ── 상세 화면 공통 틀 ──
LNB = {
    "news": ("소식", [("news.html", "공지사항"), ("activity.html", "활동소식"), ("schedule.html", "행사일정")]),
    "archive": ("자료실", [("archive.html", "업무자료"), ("rules.html", "정관 및 제규정"), ("forms.html", "서식 자료"), ("video.html", "영상자료"), ("song.html", "새농민의 노래"), ("sign.html", "농장간판 설치 안내")]),
}

def detail_page(post, board, list_href, list_name, menu_key, badge, prev_next):
    title, files = post["title"], post["files"]
    lnb_title, items = LNB[menu_key]
    lnb = "\n".join(f'\t\t\t\t<li class="lnb-item{" active" if h == list_href else ""}"><a href="{h}" class="lnb-btn lnb-link"{" aria-current=\"page\"" if h == list_href else ""}>{n}</a></li>' for h, n in items)
    attach = ""
    if files:
        lis = "\n".join(
            f'''\t\t\t\t\t\t<li>
\t\t\t\t\t\t\t{file_badges([f])}
\t\t\t\t\t\t\t<span class="sn-attach__name">{esc(f["name"])}</span>
\t\t\t\t\t\t\t<span class="sn-attach__size">{size(f["size"])}</span>
\t\t\t\t\t\t\t<a href="content/{board}/{esc(f["path"])}" download class="krds-btn small secondary sn-attach__btn" aria-label="{esc(f["name"])} 내려받기"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 4v11M7 10l5 5 5-5M5 20h14" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg> 내려받기</a>
\t\t\t\t\t\t</li>''' for f in files)
        attach = f'''
\t\t\t\t<section class="sn-attach" aria-labelledby="attach-title">
\t\t\t\t\t<h3 id="attach-title" class="sn-attach__title">첨부파일 <span>{len(files)}개</span></h3>
\t\t\t\t\t<ul class="sn-attach__list">
{lis}
\t\t\t\t\t</ul>
\t\t\t\t</section>
'''
    pn = ""
    for label, p in prev_next:
        if p:
            pn += f'''\t\t\t\t<a href="{p["_page"]}" class="sn-prevnext__item">
\t\t\t\t\t<span class="sn-prevnext__label">{label}</span>
\t\t\t\t\t<span class="sn-prevnext__tit">{esc(p["title"])}</span>
\t\t\t\t</a>\n'''
    badge_html = f'<span class="krds-badge bg-light-primary">{esc(badge)}</span>\n\t\t\t\t\t' if badge else ""
    return f'''<main id="container" class="sn-sub">

	<div class="sn-sub__top">
		<div class="inner">
			<nav class="krds-breadcrumb-wrap" aria-label="현재 경로" id="breadcrumb">
				<ol class="breadcrumb">
					<li class="home"><a href="index.html" class="txt">홈</a></li>
					<li><a href="{items[0][0]}" class="txt">{lnb_title}</a></li>
					<li><a href="{list_href}" class="txt">{list_name}</a></li>
				</ol>
			</nav>
			<p class="sn-sub__title sn-sub__title--sm">{list_name}</p>
		</div>
	</div>

	<div class="inner sn-sub__body">

		<nav class="krds-side-navigation sn-lnb" aria-label="{lnb_title} 메뉴">
			<h2 class="lnb-tit">{lnb_title}</h2>
			<ul class="lnb-list">
{lnb}
			</ul>
		</nav>

		<div class="sn-content">
			<article class="sn-view">
				<header class="sn-view__head">
					{badge_html}<h2 class="sn-view__title">{esc(title)}</h2>
					<dl class="sn-view__meta">
						<div><dt>작성</dt><dd>{esc(post["writer"] or "사무국")}</dd></div>
						<div><dt>등록일</dt><dd><time datetime="{d10(post["date"])}">{dot(post["date"])}</time></dd></div>
					</dl>
					<div class="sn-view__tools">
						<button type="button" class="krds-btn medium text" onclick="window.print()"><i class="svg-icon ico-print"></i> 인쇄</button>
						<button type="button" class="krds-btn medium text sn-copy-link"><i class="svg-icon ico-share"></i> 주소 복사</button>
					</div>
				</header>
{attach}
				<div class="sn-view__body sn-view__body--import">
{clean_body(post["body_html"], board)}
				</div>
			</article>

			<nav class="sn-prevnext" aria-label="이전 글, 다음 글">
{pn}			</nav>

			<div class="sn-view__foot">
				<a href="{list_href}" class="krds-btn large tertiary">목록으로</a>
			</div>
		</div>
	</div>
</main>
'''

def replace_block(text, start_pat, end_tag, new_inner, name):
    m = re.search(start_pat, text)
    if not m: raise SystemExit(f"{name}: 바꿀 위치를 찾지 못했어요 ({start_pat})")
    s = m.end(); e = text.index(end_tag, s)
    return text[:s] + "\n" + new_inner + "\n" + text[e:]

def main():
    registry = {}
    # 1) 파일 복사
    for board in ["notice", "region", "forms"]:
        src = DATA / board
        if src.exists():
            for sub in ["images", "files"]:
                if (src / sub).exists():
                    shutil.copytree(src / sub, CONTENT / board / sub, dirs_exist_ok=True)

    # 2) 상세 화면
    specs = [  # 게시판, 접두어, 목록, 목록이름, 주메뉴
        ("notice", "n", "news.html", "공지사항", "news"),
        ("region", "a", "activity.html", "활동소식", "news"),
        ("forms", "f", "forms.html", "서식 자료", "archive"),
    ]
    posts_by = {}
    for board, prefix, list_href, list_name, menu in specs:
        posts = load(board)
        for p in posts: p["_page"] = f"{prefix}-{p['no']}.html"
        posts_by[board] = posts
        for i, p in enumerate(posts):
            tag, _ = split_tag(p["title"]) if board == "region" else ("", "")
            badge = "공지" if p.get("notice") else tag
            newer = posts[i - 1] if i > 0 else None
            older = posts[i + 1] if i + 1 < len(posts) else None
            body = detail_page(p, board, list_href, list_name, menu, badge, [("다음 글", newer), ("이전 글", older)])
            (PAGES / p["_page"]).write_text(body, encoding="utf-8")
            registry[p["_page"]] = [f"{p['title'][:60]} | {list_name} | {SITE}", f"{list_name}: {p['title'][:80]}", menu, list_href]

    # 3) 공지사항 목록
    notice = posts_by.get("notice", [])
    if notice:
        rows = []
        num = len(notice)
        for p in notice:
            first = '<span class="krds-badge bg-light-primary">공지</span>' if p.get("notice") else str(num)
            rows.append(f'''\t\t\t\t\t\t<tr{' class="is-notice"' if p.get("notice") else ""}>
\t\t\t\t\t\t\t<td class="t-num">{first}</td>
\t\t\t\t\t\t\t<td class="t-tit"><a href="{p["_page"]}">{esc(p["title"])}</a></td>
\t\t\t\t\t\t\t<td class="t-file">{file_badges(p["files"])}</td>
\t\t\t\t\t\t\t<td class="t-date">{dot(p["date"])}</td>
\t\t\t\t\t\t\t<td class="t-hit">-</td>
\t\t\t\t\t\t</tr>''')
            num -= 1
        t = (PAGES / "news.html").read_text(encoding="utf-8")
        t = replace_block(t, r'<table class="tbl col data">[\s\S]*?<tbody>', "</tbody>", "\n".join(rows) + "\n\t\t\t\t\t", "news.html")
        t = re.sub(r'전체 <strong>[\d,]+</strong>건 <span>\([^)]*\)</span>', f'전체 <strong>{len(notice)}</strong>건 <span>(1/1 쪽)</span>', t)
        (PAGES / "news.html").write_text(t, encoding="utf-8")

    # 4) 활동소식 갤러리
    region = posts_by.get("region", [])
    if region:
        cards = []
        for p in region:
            tag, tit = split_tag(p["title"])
            img = re.search(r"src=[\"'](images/[^\"']+)[\"']", p["body_html"])
            thumb = f'<img src="content/region/{img.group(1)}" alt="" loading="lazy">' if img else ""
            color = "bg-light-primary" if tag in ("중앙회", "") or tag.startswith("제") else "bg-light-success"
            label = "중앙회" if tag.startswith("제") else (tag or "중앙회")
            cards.append(f'''\t\t\t\t<li>
\t\t\t\t\t<a href="{p["_page"]}" class="sn-gallery__card">
\t\t\t\t\t\t<div class="sn-gallery__img sn-gallery__img--photo">{thumb}</div>
\t\t\t\t\t\t<div class="sn-gallery__body">
\t\t\t\t\t\t\t<span class="krds-badge {color}">{esc(label)}</span>
\t\t\t\t\t\t\t<p class="sn-gallery__tit">{esc(tit)}</p>
\t\t\t\t\t\t\t<time class="sn-gallery__date">{dot(p["date"])}</time>
\t\t\t\t\t\t</div>
\t\t\t\t\t</a>
\t\t\t\t</li>''')
        t = (PAGES / "activity.html").read_text(encoding="utf-8")
        t = replace_block(t, r'<ul class="sn-gallery">', "</ul>", "\n".join(cards) + "\n\t\t\t", "activity.html")
        t = re.sub(r'전체 <strong>[\d,]+</strong>건', f'전체 <strong>{len(region)}</strong>건', t, count=1)
        (PAGES / "activity.html").write_text(t, encoding="utf-8")

    # 5) 서식 자료
    forms = posts_by.get("forms", [])
    if forms:
        rows, num = [], len(forms)
        for p in forms:
            m = re.match(r"\s*\(([^)]{1,8})\)\s*(.*)", p["title"])
            cate, tit = (m.group(1), m.group(2)) if m else ("자료", p["title"])
            rows.append(f'''\t\t\t\t\t\t<tr>
\t\t\t\t\t\t\t<td class="t-num">{num}</td>
\t\t\t\t\t\t\t<td class="t-cate">{esc(cate)}</td>
\t\t\t\t\t\t\t<td class="t-tit"><a href="{p["_page"]}">{esc(tit)}</a></td>
\t\t\t\t\t\t\t<td class="t-file">{file_badges(p["files"])}</td>
\t\t\t\t\t\t\t<td class="t-date">{dot(p["date"])}</td>
\t\t\t\t\t\t</tr>''')
            num -= 1
        t = (PAGES / "forms.html").read_text(encoding="utf-8")
        t = replace_block(t, r'<table class="tbl col data">[\s\S]*?<tbody>', "</tbody>", "\n".join(rows) + "\n\t\t\t\t\t", "forms.html")
        t = t.replace('<p class="sn-draft-wrap"><span class="sn-draft">서식 목록 예시</span></p>\n', "")
        (PAGES / "forms.html").write_text(t, encoding="utf-8")

    # 6) 메인 화면 소식 목록 (공지 / 중앙회 / 지역)
    t = (PAGES / "index.html").read_text(encoding="utf-8")
    boards = list(re.finditer(r'<ul class="sn-board">', t))
    def li(p, badge=""):
        b = f'<span class="krds-badge {badge[1]}">{esc(badge[0])}</span>' if badge else ""
        return f'\t\t\t\t\t\t\t\t<li><a href="{p["_page"]}">{b}<span class="sn-board__tit">{esc(split_tag(p["title"])[1] if badge or p in region else p["title"])}</span><time datetime="{d10(p["date"])}">{dot(p["date"])}</time></a></li>'
    central = [p for p in region if split_tag(p["title"])[0] in ("중앙회",) or split_tag(p["title"])[0].startswith("제")][:4]
    local = [p for p in region if p not in central][:4]
    lists = [
        [li(p, ("공지", "bg-light-primary") if p.get("notice") else "") for p in notice[:4]],
        [li(p) for p in central],
        [li(p, (split_tag(p["title"])[0], "bg-light-success")) for p in local],
    ]
    for m, items in reversed(list(zip(boards[:3], lists))):
        if not items: continue
        s = m.end(); e = t.index("</ul>", s)
        t = t[:s] + "\n" + "\n".join(items) + "\n\t\t\t\t\t\t\t" + t[e:]
    (PAGES / "index.html").write_text(t, encoding="utf-8")

    (ROOT / "tools" / "generated_pages.json").write_text(json.dumps(registry, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"상세 화면 {len(registry)}개 생성, 목록 교체: 공지 {len(notice)} · 활동 {len(region)} · 서식 {len(forms)}")

if __name__ == "__main__":
    main()
