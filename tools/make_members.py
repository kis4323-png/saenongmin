"""새농민 찾기 검색 데이터 만들기

1) 지금: 기존 누리집 '중앙회 집행간부' 페이지의 임원 23명(공개 정보)을 샘플로 넣습니다.
2) 나중에: 사무국 회원 명단 엑셀을 'CSV(쉼표로 분리)'로 저장해 아래 위치에 두고 다시 실행하면 전체 회원이 들어갑니다.
      ..\\saenongmin-migration\\private\\members.csv
   열 이름(첫 줄): 시도, 구군, 농축협, 회원성명, 배우자성명, 수상년도, 주소, 전화번호1, 전화번호2, 주작목, 농장명, 비고
   (엑셀 파일 그대로(.xlsx) 쓰려면 openpyxl 설치 후 members.xlsx 로 두면 됩니다)

만들어지는 파일
- content/members/members.js       : 공개 시안용 (이름 가운데 가림, 주소는 시·군까지, 전화번호 없음)  → GitHub에 올라감
- content/members/members_full.js  : 실명·주소·전화번호 전체 (내 컴퓨터 발표용)  → .gitignore 로 GitHub에 안 올라감
사용: python tools/make_members.py
"""
import csv, json, pathlib, re

ROOT = pathlib.Path(__file__).resolve().parent.parent
PRIV = ROOT.parent / "saenongmin-migration" / "private"
OUT = ROOT / "content" / "members"

OFFICERS = [  # (직책, 이름) — 기존 누리집 공개 페이지 기준
    ("중앙회장", "문재용"), ("부회장(강원)", "장용한"), ("부회장(충남)", "이주기"), ("부회장(전남)", "김성열"),
    ("부회장(경북)", "최영호"), ("부회장(서울)", "조강희"), ("부회장(대전)", "박노창"), ("경기회장", "김인산"),
    ("충북회장", "이용석"), ("전북회장", "한강희"), ("경남회장", "김해민"), ("제주회장", "김종우"),
    ("부산회장", "김승배"), ("대구회장", "권대오"), ("인천회장", "최진수"), ("광주회장", "노홍기"),
    ("울산회장", "권도영"), ("세종회장", "이종철"), ("감사", "강제석"), ("감사", "조성수"),
    ("사무총장", "이기성"), ("사업부장", "정시창"), ("사업부장", "송종헌"),
]
SIDO = "서울 부산 대구 인천 광주 대전 울산 세종 경기 강원 충북 충남 전북 전남 경북 경남 제주".split()

def officer_rows():
    rows = []
    for i, (role, name) in enumerate(OFFICERS, 1):
        m = re.search(r"\((.+?)\)", role) or re.match(r"(" + "|".join(SIDO) + ")", role)
        sido = m.group(1) if m else ""
        rows.append({"name": name, "spouse": "", "role": role, "sido": sido, "gugun": "", "coop": "", "year": "",
                     "crop": "", "farm": "", "addr": "", "tel": "", "photo": f"content/members/photos/officer_{i:02d}.jpg", "public": True})
    return rows

def read_members():
    rows = []
    csv_path, xlsx_path = PRIV / "members.csv", PRIV / "members.xlsx"
    table = []
    if xlsx_path.exists():
        import openpyxl
        ws = openpyxl.load_workbook(xlsx_path, read_only=True).active
        table = [[("" if c is None else str(c)).strip() for c in r] for r in ws.iter_rows(values_only=True)]
    elif csv_path.exists():
        for enc in ("utf-8-sig", "cp949"):
            try:
                table = list(csv.reader(csv_path.open(encoding=enc))); break
            except UnicodeDecodeError: continue
    if not table: return rows
    head = [h.replace(" ", "") for h in table[0]]
    col = lambda r, *names: next((r[head.index(n)].strip() for n in names if n in head and head.index(n) < len(r)), "")
    for r in table[1:]:
        name = col(r, "회원성명", "성명", "이름")
        if not name: continue
        tel = " / ".join(t for t in [col(r, "전화번호1", "전화1"), col(r, "전화번호2", "전화2", "휴대폰")] if t)
        rows.append({"name": name, "spouse": col(r, "배우자성명", "배우자"), "role": col(r, "비고"),
                     "sido": col(r, "시도", "시/도"), "gugun": col(r, "구군", "구/군", "시군"), "coop": col(r, "농축협", "농ㆍ축협", "농협"),
                     "year": col(r, "수상년도", "수상연도"), "crop": col(r, "주작목", "작목"), "farm": col(r, "농장명", "농장"),
                     "addr": col(r, "주소"), "tel": tel, "photo": "", "public": False})
    return rows

def mask(n):
    n = n.strip()
    if len(n) <= 1: return n
    if len(n) == 2: return n[0] + "○"
    return n[0] + "○" * (len(n) - 2) + n[-1]

def main():
    OUT.mkdir(parents=True, exist_ok=True)
    full = officer_rows() + read_members()
    public = []
    for m in full:
        p = dict(m)
        if not m["public"]:
            p["name"], p["spouse"] = mask(m["name"]), mask(m["spouse"]) if m["spouse"] else ""
            p["addr"], p["tel"] = "", ""
        public.append(p)
    (OUT / "members.js").write_text("window.SN_MEMBERS = " + json.dumps(public, ensure_ascii=False) + ";\n", encoding="utf-8")
    (OUT / "members_full.js").write_text("window.SN_MEMBERS_FULL = " + json.dumps(full, ensure_ascii=False) + ";\n", encoding="utf-8")
    gi = ROOT / ".gitignore"
    lines = gi.read_text(encoding="utf-8").splitlines() if gi.exists() else []
    if "content/members/members_full.js" not in lines:
        gi.write_text("\n".join(lines + ["content/members/members_full.js"]) + "\n", encoding="utf-8")
    print(f"검색 데이터: 임원 {len(OFFICERS)}명 + 회원 {len(full) - len(OFFICERS)}명")

if __name__ == "__main__":
    main()
