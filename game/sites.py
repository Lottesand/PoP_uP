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
