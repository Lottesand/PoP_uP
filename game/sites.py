# Chrome에서 여는 가상 사이트: 네이버(홈 · 검색) · 네이버 카페(목록 · 글) · 나무위키, 그리고 보스가 띄우는 광고 팝업 창.
# 그리는 함수는 (app, l, b, w, y)를 받는다. y = 페이지 윗변. 누를 곳은 app.links, 밟을 곳은 app.steps에 넣는다.
import time
from urllib.parse import quote, unquote

import gfx
import textbox
import uiblocks
from apps import App
from config import *

NAVER, CAFE, NAMU = 'naver.com', 'cafe.naver.com/popup', 'namu.wiki/w/'
GREEN, NAMU_GREEN, INK, GRAY, LINE, LINK = (
    (3, 199, 90), (0, 164, 149), (34, 34, 34), (130, 130, 130), (228, 230, 234), (0, 85, 170))

# 카페 글: 번호 → (말머리, 제목, 글쓴이, 본문, 댓글)
POSTS = {
    '1': ('공지', '카페 이용 규칙 (필독)', '운영자', ['창 테두리를 세 번 이상 찌르지 말아 주세요.', '위반 시 블루스크린 조치합니다.'],
          ['네', '이미 두 번 찔렀는데요']),
    '2': ('질문', '크롬 공룡 2페이즈 어떻게 깨나요?', '점프만20년', ['반피 되니까 익룡으로 변해서 날아다녀요...', '탭을 막 열고 영상 안으로 숨어요.'],
          ['바닥에 내리꽂은 다음이 기회임', '영상 속에 숨으면 세 번 때리면 튀어나와요', '숨은 탭을 닫아 버려도 됩니다 ㅋㅋ']),
    '3': ('자랑', '블랙홀 잡았습니다 인증', '스크롤바장인', ['스크롤바 붙잡고 버티니까 되네요.', '시스템 파일 세 개 다 지켰습니다.'], ['ㅊㅊ', '고수다']),
    '4': ('잡담', '방금 구글 검색창에서 공룡 봤다', '목격자A', ['검색창 뒤에서 튀어나왔어요. 진짜입니다.'], ['꿈꾸심?', '나도 봄']),
    '5': ('거래', '닫기 단추 팝니다 (미개봉)', '단추상회', ['한 번도 안 던진 새 상품입니다. 쿨거래 환영.'], ['최소화 단추랑 교환되나요']),
    '6': ('잡담', '미니 공룡 키우는 사람 있나요', '공룡집사', ['작을 때는 귀여운데 자꾸 뛰어듭니다.'], ['밥은 선인장 주세요']),
}
# 나무위키 문서: 이름 → (분류, [(제목, [문단])])
DOCS = {
    '크롬_공룡': ('PoP_uP의 보스', [
        ('개요', ['인터넷이 끊긴 화면에 살던 공룡. 인터넷이 켜지자 검색창 뒤로 숨어들었다.']),
        ('1페이즈', ['점프해서 짓밟고, 꼬리를 휘두르고, 선인장을 굴린다. 페이지에 구멍을 뚫고 다른 탭으로 도망치기도 한다.',
                  '착지한 뒤 1초 동안은 움직이지 못한다. 이때만 데미지가 다 들어간다.']),
        ('2페이즈', ['체력이 절반이 되면 거대한 익룡으로 진화한다. 탭을 마구 열고 닫으며 사이트 사이를 날아다닌다.',
                  '유튜브 영상 속에 숨으면 세 번 때려서 끌어낼 수 있다.']),
        ('여담', ['새끼 공룡들이 따라다닌다. 새끼라고 봐주면 안 된다.'])]),
    '포인터': ('PoP_uP의 주인공', [
        ('개요', ['바탕화면에 갇힌 손가락 커서. 화가 나면 테두리가 파랗게 변한다.']),
        ('능력', ['창 테두리를 세 번 찔러 부수고 들어간다. 단추를 뜯어 던지거나 먹는다.'])]),
    'PoP_uP': ('2D 게임', [
        ('개요', ['윈도우 10 바탕화면이 무대인 액션 플랫포머.']),
        ('등장인물', ['포인터, 크롬 공룡, 파일 융합 블랙홀 등이 있다.'])]),
}
NEWS = ['검색창 뒤 공룡 목격담 잇따라', '브라우저 탭 수십 개 저절로 열려… 이용자 혼란', '"영상 속 그림자 움직였다" 제보',
        '블루스크린, 오늘도 파랗다', '새끼 공룡 무리, 카페 게시판 습격']

SITES = {NAVER: ('NAVER', '네이버 naver 포털 검색', [('p', '네이버 메인에서 다양한 정보를 확인하세요.')]),
         CAFE: ('바탕화면 탈출 연구소 : 네이버 카페', '네이버 카페 공략 공룡 탈출', [('p', '포인터와 함께 바탕화면을 탈출하는 사람들의 모임.')])}
for _k, (_head, _title, _who, _body, _re) in POSTS.items():
    SITES['%s/%s' % (CAFE, _k)] = (_title + ' : 네이버 카페', '카페 %s %s' % (_head, ' '.join(_body)), [('p', _body[0])])
for _name, (_cat, _parts) in DOCS.items():
    SITES[NAMU + _name] = (_name.replace('_', ' ') + ' - 나무위키', '나무위키 공룡 %s' % _cat, [('p', _parts[0][1][0])])
# 보스가 여는 주소들
WILD = ['google.com', 'google.com/search?q=' + quote('공룡'), 'google.com/search?q=' + quote('익룡 피하는 법'), NAVER, CAFE, CAFE + '/2',
        CAFE + '/6', NAMU + '크롬_공룡', NAMU + 'PoP_uP', NAMU + '포인터', 'naver.com/search?q=' + quote('공룡'), 'youtube.com',
        'youtube.com/watch?v=v4', 'youtube.com/watch?v=v2', 'bug.report', 'escape.guide']


def owns(url):
    return url == NAVER or url.startswith((NAVER + '/', 'cafe.naver.com', NAMU))


def title_of(url):
    if url.startswith(NAVER + '/search?q='):
        return unquote(url.split('=', 1)[1]) + ' : 네이버 검색'
    return SITES[url][0] if url in SITES else None


def draw(app, l, b, w, y):
    url = app.url
    if url == NAVER:
        naver_home(app, l, b, w, y)
    elif url.startswith(NAVER + '/search?q='):
        naver_search(app, l, b, w, y, unquote(url.split('=', 1)[1]))
    elif url.startswith(CAFE):
        cafe(app, l, b, w, y, url[len(CAFE) + 1:])
    else:
        namu(app, l, b, w, y, url[len(NAMU):])


def favicon(url, x, cy):
    c, ch = (NAMU_GREEN, '나') if url.startswith(NAMU) else (GREEN, 'N')
    gfx.round_rect(x, cy - 8, 16, 16, 3, c)
    gfx.text(ch, x + 8, cy, 11, WHITE, FONT_BOLD, align='center')


def link(app, label, x, cy, url, size=14, color=INK, bold=False):
    tw = gfx.text(label, x, cy, size, color, FONT_BOLD if bold else FONT)
    app.links.append(((x, cy - size, tw, size * 2), url))
    return tw


def card(app, key, l, b, w, h, step=True):
    """흰 상자. 위를 밟을 수 있고 뜯을 수도 있다"""
    gfx.fill(l, b, w, h, WHITE)
    gfx.frame(l, b, w, h, LINE)
    uiblocks.add(key, l, b + h - min(h, 60), min(w, 240), min(h, 60))
    if step:
        app.steps.append((l, l + w, b + h))


# ==================================================================== 네이버
def naver_bar(app, l, b, w, h):
    """초록 검색창"""
    app.nsearch_rect = (l, b, w, h)
    focused = textbox.focus is app.nsearch
    gfx.round_frame(l, b, w, h, h // 2, GREEN, t=2)
    gfx.round_rect(l + 8, b + 8, h - 16, h - 16, 6, GREEN)
    gfx.text('N', l + h / 2, b + h / 2, 18, WHITE, FONT_BOLD, align='center')
    gfx.push_clip(l + h, b, w - 2 * h, h)
    if app.nsearch.text or focused:
        app.nsearch.draw(l + h + 6, b + h - (h - 24) / 2, 24, 16, INK, focused)
    else:
        gfx.text('검색어를 입력해 주세요.', l + h + 6, b + h / 2, 15, GRAY)
    gfx.pop_clip()
    gfx.symbol(chr(0xE721), l + w - h / 2, b + h / 2, 17, GREEN)
    uiblocks.add('naver-search', l, b, w, h)
    app.steps.append((l + 20, l + w - 20, b + h))


def naver_home(app, l, b, w, y):
    top = y + app.tab.scroll
    gfx.fill(l, b, w, y - b, (245, 247, 248))
    cx = l + w / 2
    gfx.fill(l, top - 130, w, 130, WHITE)
    sw = min(620, w - 80)
    naver_bar(app, cx - sw / 2, top - 92, sw, 52)
    # 서비스 줄
    names = [('메일', None), ('카페', CAFE), ('블로그', CAFE + '/3'), ('쇼핑', CAFE + '/5'), ('뉴스', NAVER + '/search?q=' + quote('공룡')),
             ('지도', None), ('웹툰', None), ('위키', NAMU + '크롬_공룡')]
    bw = min(84, (w - 60) / len(names))
    x = cx - bw * len(names) / 2
    for i, (name, url) in enumerate(names):
        bx = x + i * bw + (bw - 48) / 2
        gfx.round_rect(bx, top - 188, 48, 44, 12, WHITE)
        gfx.text(name[0], bx + 24, top - 166, 17, (GREEN, (66, 133, 244), (255, 137, 0), (234, 67, 53))[i % 4], FONT_BOLD,
                 align='center')
        gfx.text(name, bx + 24, top - 202, 12, INK, align='center')
        uiblocks.add('naver-svc:' + name, bx, top - 188, 48, 44)
        if url:
            app.links.append(((bx, top - 212, 48, 70), url))
    # 왼쪽: 뉴스, 오른쪽: 로그인 · 날씨
    lw = min(680, w - 360) if w > 760 else w - 60
    x0 = cx - (lw + (290 if w > 760 else 0)) / 2
    card(app, 'naver-news', x0, top - 440, lw, 216)
    gfx.text('뉴스스탠드', x0 + 18, top - 246, 15, INK, FONT_BOLD)
    gfx.line(x0, top - 266, x0 + lw, top - 266, LINE)
    for i, s in enumerate(NEWS):
        cy = top - 286 - i * 32
        gfx.fill(x0 + 18, cy - 8, 54, 18, (240, 244, 248))
        gfx.text('속보' if i == 0 else '단독' if i == 1 else '연합', x0 + 45, cy, 11, GRAY, align='center')
        link(app, s, x0 + 84, cy, NAVER + '/search?q=' + quote('공룡'))
    card(app, 'naver-cafe', x0, top - 640, lw, 176)
    gfx.text('지금 뜨는 카페 글', x0 + 18, top - 486, 15, INK, FONT_BOLD)
    for i, k in enumerate(('2', '4', '6', '5')):
        link(app, '[%s] %s' % POSTS[k][:2], x0 + 18, top - 520 - i * 30, '%s/%s' % (CAFE, k))
    if w > 760:
        rx = x0 + lw + 20
        card(app, 'naver-me', rx, top - 340, 270, 116)
        gfx.circle(rx + 44, top - 270, 24, (222, 226, 230))
        gfx.text('포인터님', rx + 82, top - 260, 15, INK, FONT_BOLD)
        gfx.text('메일 0   카페 6   페이 0원', rx + 82, top - 284, 12, GRAY)
        link(app, '내 카페 가기', rx + 20, top - 320, CAFE, 13, GREEN)
        card(app, 'naver-weather', rx, top - 500, 270, 136)
        gfx.text('오늘의 날씨', rx + 18, top - 388, 14, INK, FONT_BOLD)
        gfx.text('-2°', rx + 18, top - 432, 36, (66, 133, 244), FONT_SEMILIGHT)
        gfx.text('버그 떼 주의 · 익룡 바람 강함', rx + 18, top - 476, 12, GRAY)


def naver_search(app, l, b, w, y, q):
    from browser import search_sites, search_videos, draw_art, YT
    top = y + app.tab.scroll
    naver_bar(app, l + 40, top - 66, min(620, w - 80), 48)
    x = l + 48
    for i, (name, url) in enumerate((('통합', None), ('카페', CAFE), ('동영상', YT + '/results?search_query=' + quote(q)), ('뉴스', None),
                                     ('위키', NAMU + '크롬_공룡'))):
        tw = gfx.text(name, x, top - 92, 14, GREEN if i == 0 else GRAY, FONT_BOLD if i == 0 else FONT)
        if url:
            app.links.append(((x - 6, top - 106, tw + 12, 28), url))
        x += tw + 30
    gfx.line(l, top - 108, l + w, top - 108, LINE)
    width = min(760, w - 80)
    cy = top - 124
    videos = search_videos(q)
    if videos:
        card(app, 'nv-video', l + 40, cy - 170, width, 162)
        gfx.text('동영상', l + 58, cy - 30, 15, INK, FONT_BOLD)
        for i, v in enumerate(videos[:3]):
            vx = l + 58 + i * 210
            if vx + 190 > l + 40 + width:
                break
            draw_art(v[3], vx, cy - 138, 160, 90)
            gfx.text(gfx.wrap(v[1], 180, 12, max_lines=1)[0], vx, cy - 154, 12, INK)
            app.links.append(((vx, cy - 164, 180, 116), YT + '/watch?v=' + v[0]))
        cy -= 186
    for u, t in search_sites(q)[:6]:
        card(app, 'nv:' + u, l + 40, cy - 96, width, 86)
        gfx.text(u.split('/')[0], l + 58, cy - 30, 12, GRAY)
        link(app, t, l + 58, cy - 54, u, 17, LINK, True)
        from browser import SITES as ALL
        gfx.text(next((p[1] for p in ALL[u][2] if p[0] == 'p'), '')[:50], l + 58, cy - 80, 13, INK)
        cy -= 104


# ==================================================================== 네이버 카페
def cafe(app, l, b, w, y, post):
    top = y + app.tab.scroll
    gfx.fill(l, b, w, y - b, WHITE)
    gfx.fill(l, top - 96, w, 96, (28, 60, 46))
    for i in range(24):                                     # 대문 그림: 도트 언덕
        gfx.fill(l + i * w / 24, top - 96, w / 24 + 1, 14 + (i * 37 % 5) * 6, (40, 90, 66))
    gfx.text('바탕화면 탈출 연구소', l + 40, top - 44, 28, WHITE, FONT_BOLD)
    gfx.text('cafe.naver.com/popup', l + 42, top - 74, 12, (180, 215, 195))
    app.links.append(((l + 36, top - 84, 330, 70), CAFE))
    app.steps.append((l + 20, l + w - 20, top - 96))
    side = 210 if w > 700 else 0
    if side:
        card(app, 'cafe-side', l + 20, top - 400, side - 30, 288)
        gfx.text('회원 1,024명', l + 36, top - 138, 14, INK, FONT_BOLD)
        gfx.text('매니저 운영자', l + 36, top - 162, 12, GRAY)
        link(app, '카페 글쓰기', l + 36, top - 190, CAFE, 13, GREEN, True)
        gfx.line(l + 30, top - 206, l + side - 20, top - 206, LINE)
        for i, name in enumerate(('전체글보기', '공지사항', '질문과 답변', '공략 자랑', '자유 잡담', '중고 거래')):
            link(app, name, l + 36, top - 228 - i * 28, CAFE, 13)
    x0, width = l + side + 20, w - side - 50
    if post in POSTS:
        head, title, who, body, replies = POSTS[post]
        gfx.text(head, x0, top - 124, 13, GREEN)
        gfx.text(title, x0, top - 152, 21, INK, FONT_BOLD)
        gfx.text('%s   조회 %d' % (who, 300 + int(post) * 77), x0, top - 180, 12, GRAY)
        gfx.line(x0, top - 196, x0 + width, top - 196, LINE)
        cy = top - 226
        for ln in body:
            gfx.text(ln, x0, cy, 15, INK)
            cy -= 30
        cy -= 20
        card(app, 'cafe-like', x0, cy - 40, 120, 40)
        gfx.text('좋아요 %d' % (len(title) * 3), x0 + 60, cy - 20, 13, CLOSE_RED, align='center')
        cy -= 72
        gfx.text('댓글 %d' % len(replies), x0, cy, 14, INK, FONT_BOLD)
        cy -= 18
        for i, r in enumerate(replies):
            card(app, 'cafe-re:%d' % i, x0, cy - 50, width, 44)
            gfx.circle(x0 + 24, cy - 28, 13, (222, 226, 230))
            gfx.text(r, x0 + 50, cy - 28, 14, INK)
            cy -= 54
        link(app, '목록', x0, cy - 24, CAFE, 14, LINK)
        return
    gfx.text('전체글보기', x0, top - 126, 19, INK, FONT_BOLD)
    gfx.fill(x0, top - 146, width, 2, INK)
    app.steps.append((x0, x0 + width, top - 145))
    for i, (k, (head, title, who, body, replies)) in enumerate(POSTS.items()):
        cy = top - 170 - i * 44
        gfx.text(head, x0 + 6, cy, 12, CLOSE_RED if k == '1' else GRAY)
        tw = link(app, title, x0 + 60, cy, '%s/%s' % (CAFE, k), 15, INK, k == '1')
        gfx.text('[%d]' % len(replies), x0 + 66 + tw, cy, 12, CLOSE_RED)
        gfx.text(who, x0 + width - 10, cy, 12, GRAY, align='right')
        gfx.line(x0, cy - 22, x0 + width, cy - 22, LINE)
        uiblocks.add('cafe:' + k, x0, cy - 20, min(width, 420), 40)
        if i % 2:
            app.steps.append((x0, x0 + width * 0.55, cy - 22))


# ==================================================================== 나무위키
def namu(app, l, b, w, y, name):
    top = y + app.tab.scroll
    gfx.fill(l, b, w, y - b, (245, 245, 245))
    gfx.fill(l, top - 50, w, 50, NAMU_GREEN)
    gfx.text('나무위키', l + 30, top - 25, 19, WHITE, FONT_BOLD)
    x = l + 150
    for label in ('최근 변경', '최근 토론', '특수 기능'):
        x += gfx.text(label, x, top - 25, 13, WHITE) + 24
    gfx.fill(l + w - 220, top - 40, 196, 30, WHITE)
    gfx.text('여기에서 검색', l + w - 208, top - 25, 13, GRAY)
    uiblocks.add('namu-search', l + w - 220, top - 40, 196, 30)
    app.steps.append((l + w - 220, l + w - 24, top - 10 if top <= y else y - 10))
    width = min(860, w - 60)
    x0 = l + 30
    doc = DOCS.get(name)
    ph = 110 if doc is None else 250 + sum(60 + 26 * sum(len(gfx.wrap(p, width - 60, 15, max_lines=4)) for p in ps)
                                           for t, ps in doc[1])
    card(app, 'namu-page', x0, top - 70 - ph, width, ph)
    gfx.text(name.replace('_', ' '), x0 + 24, top - 104, 28, INK, FONT_BOLD)
    if doc is None:
        gfx.text('해당 문서를 찾을 수 없습니다.', x0 + 24, top - 146, 15, GRAY)
        return
    for i, label in enumerate(('편집', '토론', '역사')):
        bx = x0 + width - 220 + i * 66
        gfx.frame(bx, top - 118, 62, 30, (204, 204, 204))
        gfx.text(label, bx + 31, top - 103, 13, INK, align='center')
        uiblocks.add('namu-btn:' + label, bx, top - 118, 62, 30)
    gfx.frame(x0 + 24, top - 164, width - 48, 30, (204, 204, 204))
    gfx.text('분류: ' + doc[0], x0 + 36, top - 149, 13, LINK)
    # 목차: 네모 상자 (발판)
    th = 34 + 24 * len(doc[1])
    gfx.fill(x0 + 24, top - 180 - th, 230, th, (250, 250, 250))
    gfx.frame(x0 + 24, top - 180 - th, 230, th, (204, 204, 204))
    app.steps.append((x0 + 24, x0 + 254, top - 180))
    uiblocks.add('namu-toc', x0 + 24, top - 180 - th, 230, th)
    gfx.text('목차', x0 + 40, top - 198, 15, INK, FONT_BOLD)
    for i, (t, ps) in enumerate(doc[1]):
        gfx.text('%d. %s' % (i + 1, t), x0 + 40, top - 226 - i * 24, 13, LINK)
    cy = top - 206 - th
    for i, (t, ps) in enumerate(doc[1]):
        gfx.text('%d. %s' % (i + 1, t), x0 + 24, cy, 20, INK, FONT_BOLD)
        gfx.line(x0 + 24, cy - 20, x0 + width - 24, cy - 20, (204, 204, 204))
        if i % 2 == 0:
            app.steps.append((x0 + 24 + i * 40, x0 + width * 0.6, cy - 20))
        cy -= 40
        for p in ps:
            for ln in gfx.wrap(p, width - 60, 15, max_lines=4):
                gfx.text(ln, x0 + 30, cy, 15, INK)
                cy -= 26
        cy -= 12
    for other in DOCS:
        if other != name:
            x0 += link(app, other.replace('_', ' '), x0 + 24, cy, NAMU + other, 13, LINK) + 20


# ==================================================================== 광고 팝업 (보스가 띄운다)
ADS = [((255, 226, 89), (200, 30, 30), '축하합니다!', '100만 번째 방문자입니다'),
       ((60, 20, 110), (255, 255, 255), '공룡이 근처에 있습니다', '지금 바로 확인하세요'),
       ((20, 140, 90), (255, 255, 255), 'PC가 느려졌나요?', '탭을 999개 열어 보세요'),
       ((230, 60, 120), (255, 255, 255), '무료 선인장 증정', '오늘 하루만')]


class AdPopup(App):
    """몇 초 뒤 스스로 닫히는 이상한 인터넷 창"""
    group, icon = 'dialog', 'browser'
    caption = ('close',)
    resizable = taskbar = False
    size = (320, 210)
    LIFE = 5.0
    made = 0

    def __init__(self, x, y):
        AdPopup.made += 1
        self.key = 'ad#%d' % AdPopup.made
        self.pos = (x, y)
        self.bg, self.fg, self.head, self.body = ADS[AdPopup.made % len(ADS)]
        self.title = self.head + ' - Chrome'
        self.left = self.LIFE           # 남은 초: 띄운 보스가 줄인다

    def draw(self, l, b, w, h, active):
        blink = int(time.time() * 4) % 2
        gfx.fill(l, b, w, h, self.bg)
        gfx.frame(l + 6, b + 6, w - 12, h - 12, self.fg if blink else self.bg, 3)
        gfx.text(self.head, l + w / 2, b + h - 56, 22, self.fg, FONT_BOLD, align='center')
        gfx.text(self.body, l + w / 2, b + h - 92, 14, self.fg, align='center')
        gfx.round_rect(l + w / 2 - 60, b + 24, 120, 36, 18, self.fg)
        gfx.text('클릭!', l + w / 2, b + 42, 15, self.bg, FONT_BOLD, align='center')
