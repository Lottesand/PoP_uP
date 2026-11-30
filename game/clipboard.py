# 파일 클립보드: 복사(Ctrl+C) · 잘라내기(Ctrl+X) · 붙여넣기(Ctrl+V). 바탕 화면과 탐색기 창이 함께 쓴다.
# 복사는 노드를 통째로 복제하고 이름 뒤에 ' - 복사본'을 붙인다 (윈도우 10과 같다). 잘라내기는 붙여넣을 때 옮긴다.
import fs

items = []                      # 클립보드에 든 노드들
text = ''                       # 글자 클립보드 (진짜 클립보드를 못 쓸 때)
use_system = True               # 진짜 윈도우 클립보드도 쓰는가 (테스트에서는 끈다)


def set_text(s):
    """글자 복사: 윈도우 클립보드에도 넣는다 (메모장에서 복사한 걸 게임 밖에서도 붙일 수 있게)"""
    global text
    text = s
    if not use_system:
        return
    try:
        from sdl2 import SDL_SetClipboardText
        SDL_SetClipboardText(s.replace('\n', '\r\n').encode('utf-8'))
    except Exception:
        pass


def get_text():
    if not use_system:
        return text
    try:
        from sdl2 import SDL_HasClipboardText, SDL_GetClipboardText
        if SDL_HasClipboardText():
            raw = SDL_GetClipboardText()
            if raw:
                return raw.decode('utf-8', 'ignore').replace('\r\n', '\n').replace('\r', '\n')
    except Exception:
        pass
    return text


mode = None                     # 'copy' | 'cut'


def copy(nodes):
    global items, mode
    items, mode = [n for n in nodes if n is not None], 'copy'
    return bool(items)


def cut(nodes):
    global items, mode
    items, mode = [n for n in nodes if n is not None and fs.deletable(n)], 'cut'
    return bool(items)


def is_cut(node):
    return mode == 'cut' and node in items


def can_paste(dest):
    return bool(items) and dest is not None and fs.can_modify(dest.resolve())


def clone(node):
    """노드를 통째로 복제한다 (폴더면 안의 것까지)"""
    n = fs.Node(node.name, node.kind, icon=node.custom_icon, lines=node.lines, app=node.app, target=node.target)
    for key in ('picture', 'code'):
        if hasattr(node, key):
            setattr(n, key, getattr(node, key))
    for child in node.children:
        n.add(clone(child))
    return n


def copy_name(dest, name):
    """'그림.png' → '그림 - 복사본.png' (또 있으면 '그림 - 복사본 (2).png')"""
    base, dot, ext = name.rpartition('.')
    if not dot or not base:
        base, ext = name, ''
    else:
        ext = '.' + ext
    return dest.unique_name(base + ' - 복사본', ext)


def paste(dest):
    """dest 폴더에 붙여넣는다. 새로 생긴(또는 옮긴) 노드 목록을 돌려준다"""
    global items, mode
    dest = dest.resolve() if dest is not None else None
    if not can_paste(dest):
        return []
    out = []
    for node in items:
        if mode == 'cut':
            if node.parent is not dest and fs.move(node, dest):
                out.append(node)
        elif not node.contains(dest):              # 폴더를 자기 안에 복사하지는 않는다
            n = clone(node)
            n.name = copy_name(dest, node.name) if any(c.name == node.name for c in dest.children) else node.name
            dest.add(n)
            out.append(n)
    if mode == 'cut':
        items, mode = [], None                     # 잘라낸 건 한 번만 붙는다
    return out
