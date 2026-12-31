"""A JSFX @gfx window, as the tests see it.

Every gfx_ call the scripts make is written from the documented signatures
(WDL's eel_lice.h, the same text REAPER's JSFX reference prints) and draws
into a PIL image, so a test can read what is on screen - each line of text
with its colour and the colour under it - and save a screenshot.

Text is measured and drawn with Liberation Sans, which has Arial's metrics,
so a label measured here is the width REAPER gives it with "Arial".

The test drives the window: mouse position and buttons, keys (queued for
gfx_getchar), files dropped, and the answer to each popup menu.
"""

import os
from PIL import Image, ImageDraw, ImageFont

FONT_DIRS = ["/usr/share/fonts/truetype/liberation", "/System/Library/Fonts/Supplemental",  # (a Mac's Arial)
             "/usr/share/fonts/truetype/dejavu"]


def _font_file(bold=False):
    for d in FONT_DIRS:
        for n in (("LiberationSans-Bold.ttf" if bold else "LiberationSans-Regular.ttf"),
                  ("Arial Bold.ttf" if bold else "Arial.ttf"),
                  ("DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf")):
            p = os.path.join(d, n)
            if os.path.exists(p):
                return p
    raise RuntimeError("no font for the gfx mock")


def luminance(rgb):
    def ch(c):
        c = c / 255.0
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = rgb[:3]
    return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)


def contrast(a, b):
    la, lb = luminance(a), luminance(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


def hexc(rgb):
    return "#%02X%02X%02X" % tuple(rgb[:3])


class Gfx:
    def __init__(self, fx, w=None, h=None):
        self.fx = fx
        self.w = w or fx.gfx_size[0] or 900
        self.h = h or fx.gfx_size[1] or 600
        self.retina = 1.0
        self.keys = []
        self.held = set()
        self.drops = []
        self.menus = []          # (menu string, x, y) shown this run
        self.menu_answer = None  # function(menu string) -> index (1-based) or 0
        self.fonts = {}
        self.font = None
        self.cursor = None
        self.frame_no = 0
        self.texts = []
        self.ops = []

    # -- wiring
    def install(self, vm):
        self.vm = vm
        B = vm.builtin
        g = self

        def col():
            v = vm
            a = max(0.0, min(1.0, v["gfx_a"]))
            return (int(round(max(0, min(1, v["gfx_r"])) * 255)),
                    int(round(max(0, min(1, v["gfx_g"])) * 255)),
                    int(round(max(0, min(1, v["gfx_b"])) * 255)), a)

        self.col = col

        @B("gfx_set")
        def gfx_set(r, gg=None, b=None, a=1.0, mode=0, dest=None, a2=None):
            if gg is None:
                gg = b = r
            vm["gfx_r"], vm["gfx_g"], vm["gfx_b"], vm["gfx_a"] = r, gg, b, a
            vm["gfx_mode"] = mode
            if dest is not None and dest != -1:
                raise AssertionError("offscreen drawing is not used")
            return 0.0

        @B("gfx_rect")
        def gfx_rect(x, y, w, h, filled=1):
            c = col()
            g.ops.append(("rect", x, y, w, h, filled, c))
            g._rect(x, y, w, h, filled, c)
            return 0.0

        @B("gfx_roundrect")
        def gfx_roundrect(x, y, w, h, r, aa=1):
            c = col()
            g.ops.append(("roundrect", x, y, w, h, c))
            g._paint(lambda d, f: d.rounded_rectangle([x, y, x + w, y + h], radius=r, outline=f), c)
            return 0.0

        @B("gfx_line")
        def gfx_line(x, y, x2, y2, aa=1):
            c = col()
            g.ops.append(("line", x, y, x2, y2, c))
            g._paint(lambda d, f: d.line([x, y, x2, y2], fill=f), c)
            return 0.0

        @B("gfx_lineto")
        def gfx_lineto(x, y, aa=1):
            x0, y0 = vm["gfx_x"], vm["gfx_y"]
            gfx_line(x0, y0, x, y)
            vm["gfx_x"], vm["gfx_y"] = x, y
            return 0.0

        @B("gfx_circle")
        def gfx_circle(x, y, r, fill=0, aa=1):
            c = col()
            g.ops.append(("circle", x, y, r, fill, c))
            if fill:
                g._paint(lambda d, f: d.ellipse([x - r, y - r, x + r, y + r], fill=f), c)
            else:
                g._paint(lambda d, f: d.ellipse([x - r, y - r, x + r, y + r], outline=f), c)
            return 0.0

        def gfx_triangle(*pts):
            c = col()
            g.ops.append(("poly", pts, c))
            xy = [(pts[i], pts[i + 1]) for i in range(0, len(pts) - 1, 2)]
            g._paint(lambda d, f: d.polygon(xy, fill=f), c)
            return 0.0
        vm.builtins["gfx_triangle"] = (gfx_triangle, ())

        @B("gfx_setfont")
        def gfx_setfont(idx, face=None, sz=None, flags=0):
            idx = int(idx)
            if face is not None:
                if idx < 1 or idx > 16:
                    raise AssertionError("font index 1..16")
                fname = vm.getstr(face)
                bold = int(flags) == ord("b")
                size = max(1, int(round(sz)))
                g.fonts[idx] = (fname, ImageFont.truetype(_font_file(bold), size), size)
            if idx not in g.fonts:
                raise AssertionError(f"font {idx} used before it was set up")
            g.font = g.fonts[idx]
            asc, desc = g.font[1].getmetrics()
            vm["gfx_texth"] = asc + desc
            return 0.0

        @B("gfx_measurestr", refs=(1, 2))
        def gfx_measurestr(s, w, h):
            text = vm.getstr(s)
            fw = g._textw(text)
            return 0.0, {1: fw, 2: vm["gfx_texth"]}

        @B("gfx_drawstr")
        def gfx_drawstr(s, flags=0, right=None, bottom=None):
            text = vm.getstr(s)
            x, y = vm["gfx_x"], vm["gfx_y"]
            tw, th = g._textw(text), vm["gfx_texth"]
            flags = int(flags)
            bx, by, bw, bh = x, y, tw, th
            if right is not None and not (flags & 256):
                if flags & 1:
                    bx = x + (right - x - tw) / 2
                elif flags & 2:
                    bx = right - tw
                if flags & 4:
                    by = y + (bottom - y - th) / 2
                elif flags & 8:
                    by = bottom - th
            c = col()
            bg = g._under(bx, by, tw, th)
            g.texts.append(dict(text=text, x=bx, y=by, w=tw, h=th, color=c[:3], bg=bg,
                                clip=(x, y, right, bottom) if right is not None else None,
                                frame=g.frame_no))
            g.ops.append(("text", text, bx, by, c))
            g._paint(lambda d, f: d.text((bx, by), text, font=g.font[1], fill=f), c)
            vm["gfx_x"] = bx + tw
            return 0.0

        @B("gfx_getchar")
        def gfx_getchar(c=0, uni=None):
            if c == 65536 or c == 65537:
                return 1 + 2 + 4 + 8
            if c:
                return 1.0 if int(c) in g.held else 0.0
            if g.keys:
                return float(g.keys.pop(0))
            return 0.0

        @B("gfx_showmenu")
        def gfx_showmenu(s):
            text = vm.getstr(s)
            g.menus.append((text, vm["gfx_x"], vm["gfx_y"]))
            if g.menu_answer is None:
                return 0.0
            return float(g.menu_answer(text))

        def gfx_getdropfile(idx, out=None):
            idx = int(idx)
            if idx < 0:
                g.drops = []
                return 0.0
            if idx >= len(g.drops):
                return 0.0
            if out is not None:
                vm.setstr(out, g.drops[idx])
            return 1.0
        vm.builtins["gfx_getdropfile"] = (gfx_getdropfile, ())

        # Offscreen pictures, for the fades: only whole copies are made to one.
        g.images = {}
        vm["gfx_dest"] = -1

        @B("gfx_setimgdim")
        def gfx_setimgdim(i, w, h):
            g.images[int(i)] = Image.new("RGB", (int(w), int(h)))
            return 1.0

        @B("gfx_blit")
        def gfx_blit(src, scale=1, rot=0):
            pic = g.img if src < 0 else g.images[int(src)]
            if vm["gfx_dest"] >= 0:
                g.images[int(vm["gfx_dest"])] = pic.copy()
            else:
                g.ops.append(("blit", src, vm["gfx_a"], (0x23, 0x27, 0x2E)))
                g.img = Image.blend(g.img, pic, max(0.0, min(1.0, vm["gfx_a"])))
                g.draw = ImageDraw.Draw(g.img)
            return 0.0

        @B("gfx_setcursor")
        def gfx_setcursor(cid, name=None):
            g.cursor = int(cid)
            return 0.0

    # -- drawing helpers
    def _textw(self, text):
        if self.font is None:
            raise AssertionError("text before gfx_setfont")
        return float(self.font[1].getlength(text))

    def _paint(self, fn, c):
        r, gg, b, a = c
        if a >= 0.999:
            fn(self.draw, (r, gg, b))
            return
        over = Image.new("RGBA", self.img.size, (0, 0, 0, 0))
        fn(ImageDraw.Draw(over), (r, gg, b, int(round(a * 255))))
        self.img = Image.alpha_composite(self.img.convert("RGBA"), over).convert("RGB")
        self.draw = ImageDraw.Draw(self.img)

    def _rect(self, x, y, w, h, filled, c):
        # LICE takes whole pixels
        x, y, w, h = int(x), int(y), int(w), int(h)
        if w <= 0 or h <= 0:
            return
        if filled:
            self._paint(lambda d, f: d.rectangle([x, y, x + w - 1, y + h - 1], fill=f), c)
        else:
            self._paint(lambda d, f: d.rectangle([x, y, x + w - 1, y + h - 1], outline=f), c)

    def _under(self, x, y, w, h):
        """The colour behind a line of text: the commonest pixel in its box."""
        x0, y0 = max(0, int(x)), max(0, int(y))
        x1, y1 = min(self.w, int(x + w) + 1), min(self.h, int(y + h) + 1)
        if x1 <= x0 or y1 <= y0:
            return None
        counts = {}
        px = self.img.load()
        step = max(1, (x1 - x0) // 40)
        for yy in range(y0, y1, max(1, (y1 - y0) // 8)):
            for xx in range(x0, x1, step):
                p = px[xx, yy]
                counts[p] = counts.get(p, 0) + 1
        return max(counts, key=counts.get)

    # -- frames
    def frame(self, mouse=None, cap=None, wheel=0, keys=(), drops=()):
        """Runs @gfx once. mouse = (x, y); cap = mouse_cap bits."""
        vm = self.vm
        vm["gfx_w"], vm["gfx_h"] = self.w, self.h
        if self.frame_no == 0:
            # REAPER leaves gfx_ext_retina as the script set it, scaled
            vm["gfx_ext_retina"] = self.retina if vm["gfx_ext_retina"] else 0
        if mouse is not None:
            vm["mouse_x"], vm["mouse_y"] = mouse
        if cap is not None:
            vm["mouse_cap"] = cap
        vm["mouse_wheel"] = wheel
        self.keys.extend(keys)
        self.drops.extend(drops)
        clr = vm["gfx_clear"]
        if clr > -1:
            c = int(clr)
            bg = (c & 255, (c >> 8) & 255, (c >> 16) & 255)
        else:
            bg = (0, 0, 0)
        self.img = Image.new("RGB", (int(self.w), int(self.h)), bg)
        self.draw = ImageDraw.Draw(self.img)
        self.texts, self.ops = [], []
        self.frame_no += 1
        self.fx.run("gfx")
        return self

    def save(self, path):
        self.img.save(path)

    # -- reading the screen
    def find(self, text):
        return [t for t in self.texts if t["text"] == text]

    def has(self, text):
        return bool(self.find(text))

    def center(self, text):
        t = self.find(text)
        if not t:
            raise AssertionError(f"{text!r} is not on screen; texts: {[x['text'] for x in self.texts][:60]}")
        t = t[0]
        return (t["x"] + t["w"] / 2, t["y"] + t["h"] / 2)

    def click(self, at, mods=0, right=False):
        """Press and release at a point (or on a label), one frame each."""
        self.menus = []
        if isinstance(at, str):
            self.frame(cap=0)   # where it is now
            at = self.center(at)
        self.frame(mouse=at, cap=0)
        self.frame(mouse=at, cap=(2 if right else 1) | mods)
        self.frame(mouse=at, cap=0)
        return self

    def drag(self, a, b, steps=8, mods=0):
        self.frame(mouse=a, cap=0)
        self.frame(mouse=a, cap=1 | mods)
        for i in range(1, steps + 1):
            t = i / steps
            self.frame(mouse=(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t), cap=1 | mods)
        self.frame(mouse=b, cap=0)
        return self

    def key(self, *codes):
        for c in codes:
            self.frame(keys=[c])
        return self


def menu_items(s):
    """gfx_showmenu's string as REAPER numbers it (WDL's
    PopulateMenuFromStr): separators and submenu titles take no number.
    Returns [(number, label, greyed, checked)]; label is before any tab."""
    out = []
    n = 1
    for field in s.split("|"):
        q = field
        greyed = checked = False
        sub = False
        while q and q[0] in ">#!<":
            if q[0] == "#":
                greyed = True
            if q[0] == "!":
                checked = True
            if q[0] == ">":
                sub = True
            q = q[1:]
        if not q or sub:
            continue
        out.append((n, q.split("\t")[0], greyed, checked))
        n += 1
    return out


def pick(label):
    """A menu answer that chooses the item with this label (as a user
    would: a greyed item cannot be chosen)."""
    def answer(s):
        for n, lab, greyed, _ in menu_items(s):
            if lab == label:
                return 0 if greyed else n
        raise AssertionError(f"no {label!r} in menu: {[x[1] for x in menu_items(s)]}")
    return answer
