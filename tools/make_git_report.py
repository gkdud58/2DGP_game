"""Git 개발활동 보고서(PDF)를 만든다: 첫 커밋, 보고서 기준일, 관찰 기간, 전체 커밋, 일별 커밋 추이(그래프), 활동 요약.
git log 에서 직접 계산해 HTML 을 만들고, Edge(또는 Chrome)로 PDF 로 저장한다.
실행: python tools/make_git_report.py        ->  Git개발활동보고서.pdf (+ git-audit-report.html)
      python tools/make_git_report.py 4      ->  Git개발활동보고서_4주차.pdf (+ git-audit-report_4주차.html)  (주차를 주면 그 이름으로 따로 만든다)
"""
import collections
import datetime
import html
import os
import pathlib
import subprocess
import sys
import time

WEEK = sys.argv[1] if len(sys.argv) > 1 else None          # 주차 (예: 4). 주면 파일 이름에 _N주차 가 붙고, 이미 있는 다른 주차의 보고서는 건드리지 않는다
SUFFIX = f'_{WEEK}주차' if WEEK else ''
OUT_HTML = f'git-audit-report{SUFFIX}.html'      # 저장소에 포함해서 제출하는 통계 보고서
OUT_PDF = f'Git개발활동보고서{SUFFIX}.pdf'
BROWSERS = (r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe',
            r'C:\Program Files\Microsoft\Edge\Application\msedge.exe',
            r'C:\Program Files\Google\Chrome\Application\chrome.exe')


def git(*args):
    return subprocess.run(('git',) + args, capture_output=True, text=True, encoding='utf-8', check=True).stdout


def collect():
    rows = [line.split('|', 2) for line in git('log', '--reverse', '--format=%ad|%an|%s', '--date=format:%Y-%m-%d %H:%M').splitlines()]
    return [(datetime.datetime.strptime(d, '%Y-%m-%d %H:%M'), a, s) for d, a, s in rows]


def chart(days, counts):
    """일별 막대 그래프 (SVG). 커밋이 없던 날도 포함해 기간 전체를 보여 준다."""
    w, h, left, bottom, top = 1000, 300, 46, 52, 22
    peak = max(counts)
    step = 10 if peak > 40 else 5
    ymax = (peak // step + 1) * step
    bw = (w - left - 10) / len(days)
    parts = [f'<svg viewBox="0 0 {w} {h}" width="100%" xmlns="http://www.w3.org/2000/svg" font-family="Malgun Gothic, sans-serif">']
    for v in range(0, ymax + 1, step):
        y = h - bottom - (h - bottom - top) * v / ymax
        parts.append(f'<line x1="{left}" y1="{y:.1f}" x2="{w - 6}" y2="{y:.1f}" stroke="#dde3ea" stroke-width="1"/>')
        parts.append(f'<text x="{left - 8}" y="{y + 4:.1f}" font-size="12" fill="#5b6672" text-anchor="end">{v}</text>')
    for i, (day, n) in enumerate(zip(days, counts)):
        x = left + i * bw
        bar_h = (h - bottom - top) * n / ymax
        if n:
            parts.append(f'<rect x="{x + 2:.1f}" y="{h - bottom - bar_h:.1f}" width="{bw - 4:.1f}" height="{bar_h:.1f}" rx="2" fill="#3b6fd4"/>')
            parts.append(f'<text x="{x + bw / 2:.1f}" y="{h - bottom - bar_h - 5:.1f}" font-size="12" font-weight="700" fill="#1f3f8f" text-anchor="middle">{n}</text>')
        if i % 2 == 0 or i == len(days) - 1:
            parts.append(f'<text x="{x + bw / 2:.1f}" y="{h - bottom + 16}" font-size="10.5" fill="#5b6672" text-anchor="middle">{day.month}/{day.day}</text>')
    parts.append(f'<line x1="{left}" y1="{h - bottom}" x2="{w - 6}" y2="{h - bottom}" stroke="#8a95a3" stroke-width="1.2"/>')
    parts.append(f'<text x="{(w + left) / 2:.0f}" y="{h - 8}" font-size="12" fill="#5b6672" text-anchor="middle">날짜</text>')
    parts.append(f'<text x="14" y="{(h - bottom + top) / 2:.0f}" font-size="12" fill="#5b6672" text-anchor="middle" transform="rotate(-90 14 {(h - bottom + top) / 2:.0f})">커밋 수</text>')
    parts.append('</svg>')
    return '\n'.join(parts)


def main():
    commits = collect()
    first = commits[0][0].date()
    today = datetime.date.today()
    last = commits[-1][0].date()
    span = (today - first).days + 1
    per_day = collections.Counter(c[0].date() for c in commits)
    days = [first + datetime.timedelta(days=i) for i in range((last - first).days + 1)]
    counts = [per_day.get(d, 0) for d in days]
    active = sorted(per_day)
    best_day, best_n = max(per_day.items(), key=lambda kv: kv[1])
    # 연속으로 커밋한 최장 일수
    streak = longest = 0
    prev = None
    for d in active:
        streak = streak + 1 if prev and (d - prev).days == 1 else 1
        longest = max(longest, streak)
        prev = d
    hours = collections.Counter(c[0].hour for c in commits)
    peak_hours = sorted(hours.items(), key=lambda kv: -kv[1])[:3]
    weekdays = '월화수목금토일'
    wd = collections.Counter(c[0].weekday() for c in commits)
    best_wd = max(wd.items(), key=lambda kv: kv[1])
    authors = sorted({c[1] for c in commits})
    total = len(commits)
    recent = [c for c in commits if (today - c[0].date()).days < 7]
    gaps = [(b - a).days - 1 for a, b in zip(active, active[1:]) if (b - a).days > 1]
    longest_gap = max(gaps) if gaps else 0

    def stat(label, value, sub=''):
        return f'<div class="stat"><div class="lab">{label}</div><div class="val">{value}</div><div class="sub">{sub}</div></div>'

    summary = [
        f'<b>{first.month}월 {first.day}일</b> 첫 커밋 이후 <b>{span}일</b> 동안 <b>{total}개</b>의 커밋을 기록했고, 커밋한 날은 총 <b>{len(active)}일</b>입니다 (하루 평균 {total / len(active):.1f}개).',
        f'커밋이 가장 많았던 날은 <b>{best_day.month}월 {best_day.day}일({weekdays[best_day.weekday()]})</b>로 <b>{best_n}개</b>입니다.',
        f'가장 오래 이어서 커밋한 기간은 <b>{longest}일</b>, 커밋이 없던 가장 긴 공백은 <b>{longest_gap}일</b>입니다.',
        f'요일별로는 <b>{weekdays[best_wd[0]]}요일</b>({best_wd[1]}개)에 가장 많이 작업했고, 시간대는 '
        + ', '.join(f'<b>{h}시</b>({n}개)' for h, n in peak_hours) + '에 몰려 있습니다.',
        f'최근 7일(보고서 기준일 포함) 동안 <b>{len(recent)}개</b>를 커밋했습니다.',
        f'작성자: {", ".join(authors)} · 현재 저장소 추적 파일 {len(git("ls-files").splitlines())}개.',
    ]

    doc = f'''<!doctype html>
<html lang="ko"><head><meta charset="utf-8"><title>Git 개발활동 보고서{f' ({WEEK}주차)' if WEEK else ''}</title>
<style>
@page {{ size: A4; margin: 16mm 15mm; }}
* {{ box-sizing: border-box; }}
body {{ font-family: "Malgun Gothic", "Apple SD Gothic Neo", sans-serif; color: #1c2430; margin: 0; font-size: 13.5px; line-height: 1.6; }}
h1 {{ font-size: 28px; margin: 0 0 4px; letter-spacing: -0.5px; }}
.subtitle {{ color: #5b6672; margin-bottom: 20px; }}
.rule {{ height: 3px; background: #3b6fd4; border-radius: 2px; margin: 10px 0 22px; }}
.stats {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 12px; margin-bottom: 26px; }}
.stat {{ border: 1px solid #d5dce6; border-radius: 10px; padding: 12px 14px; background: #f7f9fc; }}
.lab {{ font-size: 12px; color: #5b6672; }}
.val {{ font-size: 22px; font-weight: 700; color: #1f3f8f; margin: 2px 0; letter-spacing: -0.3px; }}
.sub {{ font-size: 11.5px; color: #7a8591; }}
h2 {{ font-size: 17px; margin: 26px 0 10px; padding-left: 10px; border-left: 4px solid #3b6fd4; }}
ul {{ margin: 0; padding-left: 20px; }}
li {{ margin-bottom: 7px; }}
.chart {{ border: 1px solid #d5dce6; border-radius: 10px; padding: 12px 10px 4px; }}
.note {{ color: #7a8591; font-size: 11.5px; margin-top: 6px; }}
.foot {{ margin-top: 28px; color: #8a95a3; font-size: 11px; border-top: 1px solid #e3e8ef; padding-top: 8px; }}
</style></head><body>
<h1>Git 개발활동 보고서{f" ({WEEK}주차)" if WEEK else ""}</h1>
<div class="subtitle">프로젝트 <b>Shadow</b> (2D 횡스크롤 액션 게임) · 저장소 gkdud58/2DGP_game</div>
<div class="rule"></div>
<div class="stats">
{stat('첫 커밋', first.strftime('%Y-%m-%d'), html.escape(commits[0][2]))}
{stat('보고서 기준일', today.strftime('%Y-%m-%d'), weekdays[today.weekday()] + '요일')}
{stat('관찰 기간', f'{span}일', f'{first.strftime("%m/%d")} ~ {today.strftime("%m/%d")}')}
{stat('전체 커밋', f'{total}개', f'커밋한 날 {len(active)}일')}
</div>
<h2>일별 커밋 추이</h2>
<div class="chart">{chart(days, counts)}</div>
<div class="note">막대 위 숫자는 그날의 커밋 수이며, 막대가 없는 날은 커밋이 없던 날입니다.</div>
<h2>활동 요약</h2>
<ul>
{''.join(f'<li>{line}</li>' for line in summary)}
</ul>
<div class="foot">git log 로 직접 집계 · 기준일 {today.strftime('%Y-%m-%d')}</div>
</body></html>'''
    with open(OUT_HTML, 'w', encoding='utf-8') as f:
        f.write(doc)
    browser = next((b for b in BROWSERS if os.path.exists(b)), None)
    if browser is None:
        print('Edge/Chrome 를 찾지 못했다. 만들어진', OUT_HTML, '를 브라우저에서 PDF 로 인쇄하세요.')
        return
    pdf = os.path.abspath(OUT_PDF)
    if os.path.exists(pdf):
        os.remove(pdf)
    profile = os.path.join(os.environ.get('TEMP', '.'), 'git_report_profile')      # 이미 켜져 있는 브라우저와 섞이지 않게 따로 쓴다
    result = subprocess.run([browser, '--headless=new', '--disable-gpu', f'--user-data-dir={profile}', '--no-first-run', '--no-pdf-header-footer', f'--print-to-pdf={pdf}',
                             pathlib.Path(OUT_HTML).resolve().as_uri()], capture_output=True, text=True, timeout=90)
    for _ in range(40):                                  # 브라우저가 파일을 다 쓸 때까지 잠깐 기다린다
        if os.path.exists(pdf) and os.path.getsize(pdf) > 0:
            break
        time.sleep(0.25)
    if not os.path.exists(pdf):
        print('PDF 를 만들지 못했다:', result.stderr[-400:])
        return
    print('saved', OUT_PDF)


if __name__ == '__main__':
    main()
