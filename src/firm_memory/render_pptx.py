"""Draws a slide spec v1 (docs/design/slide-spec.md) as a native 16:9 .pptx: shapes, lines and real tables, no pictures.

The model writes the spec; this module owns every coordinate. Geometry is fixed house style, measured (as a
fraction of slide width W / height H) from real board books in corpus/edgar:

  MS9   Morgan Stanley football field, 0001140361-25-035726 ...ex16-ciislide9 (also slide18 comps table)
  GS5   Goldman Sachs valuation summary, 0001104659-26-043531 ...ex99-cxiiiimg005
  PJT5  PJT Partners valuation summary, 0001193125-26-067535 ...g95008ex99_c2p5g1
  CV7   Centerview Partners public companies table, 0001104659-26-134396 ...ex16-cxxviimg008

  convention                     measured                                  used here
  side margins                   MS9 5.7% W, GS5 4.7%, CV7 6.5%            5.7% W
  title                          bold sans, ~3.5% H, dark navy, top-left    20pt bold, primary
  subtitle                       bold, accent blue, ~60% of title (MS9/GS5) 12pt bold, accent
  rule                           thin grey full-width rule under header     0.75pt grey (GS5, CV7)
  table rules                    no vertical rules; hairline row rules;     same; header bold with 1pt
                                 header bottom rule; bold median with top   bottom rule; subtotal bold +
                                 rule; tinted target rows (CV7, MS18)       1pt top rule; highlight tint
  numbers                        right-aligned, same decimals per column    right-aligned
  football field                 vertical category band ~1.7% W at left;    band 0.28in, label column to
                                 label column to ~28% W; bars ~50% of row   29% W, bar 50% of row pitch,
                                 pitch; value labels outside bar ends;      end labels outside the bar,
                                 dashed reference lines labelled at the     dashed lines labelled at top,
                                 top; diamonds with labels; dashed boxes    diamonds, dashed alt boxes,
                                 for alternative cases; grey reference rows grey reference rows
  footnotes                      Source line, then numbered notes, ~6pt,    7pt (floor 6pt), ends at 92% H
                                 directly above the footer
  footer                         rule at ~93% H; project name left, page    rule at 93% H; firm, status,
                                 number right, ~8pt (MS9, MS18)             page number

Colours come from THEME (two blue families plus greys; no bank's brand colours), never from the spec.
Text never overflows: every box is sized from its content with a font-size floor; if it cannot fit, ValueError.
"""
import contextlib
import json
import re
import shutil
import subprocess
import tempfile
import threading
import zipfile
from contextvars import ContextVar
from pathlib import Path
from xml.sax.saxutils import escape as esc, unescape

from .pptx_write import NS, RT, _rels

THEME = {
    "font": "Arial",
    "primary": "0B2D5B",      # navy family
    "primary_mid": "2F5F98",
    "accent": "2E86C1",       # sky-blue family
    "accent_light": "9CC8E8",
    "tint": "E3EEF8",
    "text": "1A1A1A",
    "grey_dark": "4D4D4D",
    "grey": "8C8C8C",
    "grey_light": "C8C8C8",
    "grey_faint": "E9E9E9",
    "white": "FFFFFF",
}

EMU_IN, PT = 914400, 12700
W, H = 12192000, 6858000              # H is the 16:9 default; render(size=...) derives the real one
MX = round(0.057 * W)                  # side margin
CW = W - 2 * MX                        # content width
TITLE_Y = 0.065                        # fractions of slide height
TITLE_PT, TITLE_FLOOR = 20, 16
SUB_PT, SUB_FLOOR = 12, 10
BODY_PT, BODY_FLOOR = 9, 7
NOTE_PT, NOTE_FLOOR = 7, 6
FOOT_RULE_Y = 0.93
NOTES_BOTTOM = 0.92
LINE = 1.2                              # line height / font size
STYLE = None                            # a house-style profile while render(style=...) runs

# Helvetica/Arial advance widths (1/1000 em) for ASCII 32..126; other characters count as 600.
_AW = [int(v) for v in (
    "278 278 355 556 556 889 667 191 333 333 389 584 278 333 278 278 556 556 556 556 556 556 556 556 556 556 "
    "278 278 584 584 584 556 1015 667 667 722 722 667 611 778 722 278 500 667 556 833 722 778 667 778 722 667 "
    "611 722 667 944 667 667 611 278 278 278 469 556 333 556 556 500 556 556 278 556 556 222 222 500 222 833 "
    "556 556 556 556 333 500 278 556 500 722 500 500 500 334 260 334 584").split()]


# House faces (profile `font`): advance widths of the face LibreOffice draws (ASCII 32..126, 1/1000 em, read from the
# font files by scripts/wave3_n_type.py), its line height (the larger of hhea and win ascent + descent, em) and how
# far its cap top sits below the top of a line box (em). An unknown face measures as Arial. Sizes stay Arial ems:
# matching cap heights instead set Citi's Work Sans 8% larger, which overshot the bank's title and broke CITI14's fit.
# "asc" is measured in LibreOffice relative to Arial's 0.19. Every face's natural line in LibreOffice is 1.2 em, but
# PowerPoint uses the font's own (taller) line, so a face whose "line" exceeds LINE is set at exactly LINE.
_widths = lambda s: [int(v) for v in s.split()]
_FACES = {
    "Arial": {"w": _AW, "line": 1.15, "asc": 0.19},
    "Carlito": {"line": 1.221, "asc": 0.265, "w": _widths(  # Calibri's metrics
        "226 326 401 498 507 715 682 221 303 303 498 498 250 306 252 386 507 507 507 507 507 507 507 507 507 507 268 "
        "268 498 498 498 463 894 579 544 533 615 488 459 631 623 252 319 520 420 855 646 662 517 673 543 459 487 642 "
        "567 890 519 487 468 307 386 307 498 498 291 479 525 423 525 498 305 471 525 229 239 455 229 799 525 527 525 "
        "525 349 391 335 525 452 715 433 453 395 314 460 314 498")},
    "Work Sans": {"line": 1.448, "asc": 0.235, "w": _widths(
        "341 272 403 639 622 856 623 234 350 350 572 604 266 510 266 437 622 390 583 583 611 582 608 561 616 617 296 "
        "296 604 604 604 542 958 660 653 686 721 638 610 724 734 296 566 656 598 854 734 748 610 748 665 641 604 708 "
        "648 961 601 572 630 348 437 348 560 539 500 566 627 560 627 577 393 532 619 266 266 567 306 953 619 600 627 "
        "627 408 527 419 617 520 836 533 516 534 351 243 351 540")},
    "Cabin": {"line": 1.465, "asc": 0.205, "w": _widths(
        "225 242 322 704 584 899 611 172 313 313 427 442 216 424 208 323 698 326 524 541 578 541 568 503 606 568 208 "
        "216 417 442 417 462 726 616 597 616 727 554 523 672 706 255 255 566 501 812 704 770 572 770 603 584 533 724 "
        "610 946 593 567 549 327 303 327 512 566 467 480 555 454 555 512 331 498 542 212 212 448 236 877 559 550 557 "
        "557 316 414 337 524 492 725 474 505 471 308 229 308 462")},
    "Nunito Sans": {"line": 1.429, "asc": 0.19, "w": _widths(
        "257 228 391 600 600 930 693 221 317 317 450 600 228 424 228 283 600 600 600 600 600 600 600 600 600 600 228 "
        "228 600 600 600 443 946 729 676 673 742 583 548 726 761 256 324 625 543 855 740 767 633 767 669 615 602 728 "
        "689 1101 650 596 589 315 283 315 600 500 500 530 583 463 583 532 333 586 568 232 236 500 296 856 568 556 583 "
        "583 358 481 350 561 515 841 525 514 463 352 265 352 600")},
    "Lato": {"line": 1.416, "asc": 0.19, "w": _widths(
        "256 269 370 580 580 802 712 204 267 267 425 580 227 372 236 452 580 580 580 580 580 580 580 580 580 580 250 "
        "262 580 580 580 448 836 677 646 668 760 578 566 730 764 280 422 662 514 928 764 800 600 800 626 542 590 736 "
        "677 1036 649 624 602 306 452 306 580 459 400 497 560 478 560 528 350 520 558 240 240 508 236 822 558 567 560 "
        "560 364 433 358 558 516 786 498 516 452 301 250 301 580")},
}
_FACES["Liberation Sans"] = _FACES["Helvetica"] = _FACES["Arial"]
# Bold advance widths of the same faces (wave 4 W; used only under a profile `fit.calib`). Arial, Nunito Sans and Lato
# from the bold font files; the others (variable fonts, Carlito) as LibreOffice draws their bold against the regular.
# Arial's bold digits are as wide as its regular digits and its bold lower case is 10% wider; the default model
# charges 8% for any bold text.
_FACES_BOLD = {
    "Arial": _widths(
        "278 333 474 556 556 889 722 238 333 333 389 584 278 333 278 278 556 556 556 556 556 556 556 556 556 556 333 "
        "333 584 584 584 611 975 722 722 722 722 667 611 778 722 278 556 722 611 833 722 778 667 778 722 667 611 722 "
        "667 944 667 667 611 333 278 333 584 556 333 556 611 556 611 556 333 611 611 278 278 556 278 889 611 611 611 "
        "611 389 556 333 611 556 778 556 556 500 389 280 389 584"),
    "Carlito": _widths(
        "226 326 438 498 507 729 705 233 311 311 498 498 258 306 266 429 507 507 507 507 507 507 507 507 507 507 276 "
        "276 498 498 498 463 899 606 561 528 630 487 458 638 630 267 331 547 423 875 660 676 532 686 562 472 494 653 "
        "592 907 551 519 478 325 429 325 498 498 299 494 536 419 536 504 316 474 536 246 256 480 246 814 536 538 536 "
        "536 356 398 346 536 473 745 460 474 397 343 475 343 498"),
    "Work Sans": _widths(
        "285 302 448 689 641 938 645 250 402 401 588 603 289 527 289 442 644 431 596 592 645 583 617 608 627 616 302 "
        "302 603 603 603 606 931 676 683 681 718 630 612 723 742 317 619 693 603 911 741 738 668 738 689 644 653 710 "
        "683 997 664 673 634 391 468 391 613 540 498 582 635 571 634 586 418 568 624 290 290 625 331 945 624 608 635 "
        "634 440 541 437 625 561 900 590 564 522 420 320 420 598"),
    "Cabin": _widths(
        "225 251 354 710 581 919 627 184 331 329 435 451 231 419 222 359 706 369 529 539 622 537 562 510 604 562 222 "
        "230 411 451 411 467 722 625 627 609 720 568 525 664 730 281 281 628 500 834 707 760 596 760 626 581 554 718 "
        "619 963 627 604 547 335 338 335 512 558 477 499 572 457 573 515 337 501 552 244 244 479 263 869 552 572 573 "
        "574 331 425 337 553 498 724 486 539 473 338 224 338 465"),
    "Nunito Sans": _widths(
        "270 248 447 600 600 945 726 242 358 358 452 600 248 434 248 313 600 600 600 600 600 600 600 600 600 600 248 "
        "248 600 600 600 459 950 744 688 679 762 597 562 736 773 281 355 664 562 868 748 785 652 785 686 631 621 738 "
        "713 1113 672 618 605 354 313 354 600 500 500 547 600 472 600 542 364 604 585 255 259 536 319 877 585 576 600 "
        "600 392 488 384 579 527 853 546 526 474 391 289 391 600"),
    "Lato": _widths(
        "243 281 396 580 580 820 724 212 274 274 425 580 234 373 238 466 580 580 580 580 580 580 580 580 580 580 258 "
        "270 580 580 580 460 844 694 658 662 760 575 566 726 770 296 430 686 520 945 770 808 619 808 643 548 600 742 "
        "694 1051 670 648 606 314 466 314 580 466 400 508 568 482 568 534 358 528 564 254 254 534 248 838 564 574 568 "
        "568 373 440 372 564 528 802 522 528 460 306 261 306 580"),
}
_FACES_BOLD["Liberation Sans"] = _FACES_BOLD["Helvetica"] = _FACES_BOLD["Arial"]
_AWT = _AW                              # widths of the title's face
_WSCALE = 1.0                           # profile font.width_scale: the real face is this much wider than the drawn one
_EXACT = False                          # the drawn face's natural line exceeds LINE: lines are set at exactly LINE
_SUBS = {}                              # real family -> substitute drawn by to_png, while render(style=...) runs
# Calibrated fit (profile `fit.calib`, opt-in; docs/research/2026-12-23-wave4-w-fit.md). The defaults below are the
# uncalibrated model, so a render without the field is unchanged.
_AWB = _AWTB = None                     # bold widths of the body and title faces; None: regular widths x 1.08
_HEAD = 1.05                            # headroom on every estimated width
_AIR = 1.0                              # scale on the fixed allowances round panels (gaps, header and title air)
_TIGHT = None                           # table line height (em) when the house row pitch is under LINE
_CELL_LINES = 3                         # lines a table body cell may wrap to
_PANELS = 6                             # panels a spec v2 tables slide may hold
_CONT = False                           # a table under a table with the same columns continues it (one header)
_MIXED = None                           # least share of the main table's type the other panel rows may be set at
_LADDER = None                          # opt-in (wave 5 AE): snap every run down to at most this many sizes


_ADVANCES = ContextVar("advances", default=None)


def text_w(text, pt, bold=False):
    """Width in EMU, with 5% headroom (and 8% more for bold) so renderer differences never overflow."""
    tab = _AWB if bold and _AWB else _AW
    # The panel solver tries the same strings at many widths and sizes.
    # Only the unscaled sum for this particular face can be shared.
    cache = _ADVANCES.get()
    key = (id(tab), text)
    units = cache.get(key) if cache is not None else None
    if units is None:
        units = sum(tab[ord(c) - 32] if 32 <= ord(c) <= 126 else 600 for c in text)
        if cache is not None and len(cache) < 8192 and len(text) <= 256:
            cache[key] = units
    return units / 1000 * pt * PT * (1.08 if bold and not _AWB else 1.0) * _HEAD * _WSCALE


def _wrap(text, pt, width, bold=False):
    lines, cur = [], ""
    for word in text.split():
        trial = f"{cur} {word}".strip()
        if text_w(trial, pt, bold) <= width:
            cur = trial
            continue
        if text_w(word, pt, bold) > width:
            return None
        lines.append(cur)
        cur = word
    return [ln for ln in lines + [cur] if ln] or [""]


def fit(text, width, height, size, floor, bold=False):
    """Largest size (0.5pt steps, not below floor) at which `text` wraps into the box; returns (size, lines)."""
    pt = size
    while pt >= floor:
        lines = _wrap(text, pt, width, bold)
        if lines and len(lines) * pt * LINE * PT <= height:
            return pt, lines
        pt -= 0.5
    raise ValueError(f"text does not fit {width / EMU_IN:.2f}in x {height / EMU_IN:.2f}in: {text[:60]!r}")


# --- shapes --------------------------------------------------------------------------------------------------

class _Slide:
    def __init__(self, h=H):
        self.parts, self.n, self.h = [], 1, h

    def _id(self):
        self.n += 1
        return self.n

    def add(self, xml):
        self.parts.append(xml)

    def trial(self):
        """A scratch slide sharing this slide's shape ids; `absorb` keeps what was drawn on it."""
        t = _Slide(self.h)
        t.n = self.n
        return t

    def absorb(self, t):
        self.parts += t.parts
        self.n = t.n


def _fill(c):
    return f'<a:solidFill><a:srgbClr val="{c}"/></a:solidFill>' if c else "<a:noFill/>"


def _ln(color=None, pt=0.75, dash=None):
    if not color:
        return '<a:ln><a:noFill/></a:ln>'
    d = f'<a:prstDash val="{dash}"/>' if dash else ""
    return f'<a:ln w="{round(pt * PT)}">{_fill(color)}{d}</a:ln>'


def _attr(value):
    return esc(value, {'"': '&quot;'})


_MARK = re.compile(r"(?:(?<=[^\W_)%])|(?<=[)%])|(?<=[^\W_)%] )|(?<=[)%] ))(?:\(\d{1,2}\))+|(?<=[a-z)])\d$")


def _markers(text):
    """[(piece, is_marker)]: footnote markers ("(1)", "(2)(3)" after a word, or one digit glued to a word's end:
    "Price1") split from the text; the pieces join back to `text`. A lone "(7)" is a number, never a marker."""
    out, i = [], 0
    for m in _MARK.finditer(text):
        out += [(text[i:m.start()], False), (m.group(0), True)]
        i = m.end()
    out.append((text[i:], False))
    return [p for p in out if p[0]] or [(text, False)]


def _run(text, pt, color=None, bold=False, italic=False, underline=False, title=False):
    if ((STYLE or {}).get("notes") or {}).get("superscript") and len(parts := _markers(text)) > 1:
        # opt-in (HOR-r2): footnote markers set as superscripts, as the banks print them
        return "".join(_run_one(t, pt, color, bold, italic, underline, title).replace(' dirty="0"', ' baseline="30000" dirty="0"', 1)
                       if sup else _run_one(t, pt, color, bold, italic, underline, title) for t, sup in parts)
    return _run_one(text, pt, color, bold, italic, underline, title)


def _run_one(text, pt, color=None, bold=False, italic=False, underline=False, title=False):
    attrs = f' sz="{round(pt * 100)}" b="{int(bold)}" i="{int(italic)}"' + (' u="sng"' if underline else "")
    f = _attr(THEME.get("font_title", THEME["font"]) if title else THEME["font"])
    pf = f' pitchFamily="{THEME["font_pitch"]}" charset="0"' if THEME.get("font_pitch") else ""  # Office's fallback
    return (f'<a:r><a:rPr lang="en-US"{attrs} dirty="0">{_fill(color or THEME["text"])}'
            f'<a:latin typeface="{f}"{pf}/><a:cs typeface="{f}"{pf}/></a:rPr><a:t>{esc(text) or "\u00a0"}</a:t></a:r>')  # empty: renderers fall back to 18pt


def _p(runs, algn="l", pt=BODY_PT, marL=0, marR=0, line=None):
    m = (f' marL="{round(marL)}"' if marL else "") + (f' marR="{round(marR)}"' if marR else "")  # indent, hang
    ln = f'<a:spcPts val="{round(pt * (line or LINE) * 100)}"/>' if _EXACT or line else '<a:spcPct val="100000"/>'
    return (f'<a:p><a:pPr algn="{algn}"{m}><a:lnSpc>{ln}</a:lnSpc><a:spcBef><a:spcPts val="0"/>'
            f'</a:spcBef></a:pPr>{"".join(runs)}<a:endParaRPr lang="en-US" sz="{round(pt * 100)}"/></a:p>')


def _xfrm(x, y, w, h, flip=False):
    attrs = ' flipH="1"' if flip else ''
    return f'<a:xfrm{attrs}><a:off x="{round(x)}" y="{round(y)}"/><a:ext cx="{round(w)}" cy="{round(h)}"/></a:xfrm>'


def shape(s, name, x, y, w, h, fill=None, line=None, prst="rect", paras=None, anchor="t", vert=None, title=False, av=""):
    nv = '<p:nvPr><p:ph type="title"/></p:nvPr>' if title else '<p:nvPr/>'
    body = "".join(paras) if paras else "<a:p><a:endParaRPr lang=\"en-US\"/></a:p>"
    v = f' vert="{vert}"' if vert else ""
    s.add(f'<p:sp><p:nvSpPr><p:cNvPr id="{s._id()}" name="{_attr(name)}"/><p:cNvSpPr/>{nv}</p:nvSpPr>'
          f'<p:spPr>{_xfrm(x, y, w, h)}<a:prstGeom prst="{prst}">{f"<a:avLst>{av}</a:avLst>" if av else "<a:avLst/>"}</a:prstGeom>'
          f'{_fill(fill)}{line or _ln()}</p:spPr><p:txBody><a:bodyPr wrap="square" lIns="0" tIns="0" rIns="0" bIns="0" '
          f'anchor="{anchor}"{v}><a:noAutofit/></a:bodyPr><a:lstStyle/>{body}</p:txBody></p:sp>')


def text(s, name, x, y, w, h, lines, pt, color=None, bold=False, algn="l", anchor="t", italic=False, fill=None, title=False):
    """A frameless text box; `lines` are already wrapped to fit."""
    shape(s, name, x, y, w, h, paras=[_p([_run(t, pt, color, bold, italic, title=title)], algn, pt) for t in lines],
          anchor=anchor, fill=fill, title=title)


def line(s, name, x1, y1, x2, y2, color, pt=0.75, dash=None):
    flip = (x2 - x1) * (y2 - y1) < 0
    s.add(f'<p:cxnSp><p:nvCxnSpPr><p:cNvPr id="{s._id()}" name="{_attr(name)}"/><p:cNvCxnSpPr/><p:nvPr/>'
          f'</p:nvCxnSpPr><p:spPr>{_xfrm(min(x1, x2), min(y1, y2), abs(x2 - x1), abs(y2 - y1), flip)}'
          f'<a:prstGeom prst="line"><a:avLst/></a:prstGeom>{_ln(color, pt, dash)}</p:spPr></p:cxnSp>')


def _border(tag, color, pt):
    if not color:
        return f'<a:{tag} w="0"><a:noFill/></a:{tag}>'
    return f'<a:{tag} w="{round(pt * PT)}">{_fill(color)}<a:prstDash val="solid"/></a:{tag}>'


def table(s, name, x, y, cols, rows):
    """rows: [{"h": emu, "cells": [{"paras": [...], "fill", "top": (color, pt), "bottom": (color, pt)}]}]."""
    grid = "".join(f'<a:gridCol w="{round(c)}"/>' for c in cols)
    trs = ""
    for r in rows:
        tcs = ""
        for c in r["cells"]:
            top, bot = c.get("top") or (None, 0), c.get("bottom") or (None, 0)
            if c.get("merged"):  # covered by the spanning cell to its left
                tcs += '<a:tc hMerge="1"><a:txBody><a:bodyPr/><a:lstStyle/><a:p/></a:txBody><a:tcPr/></a:tc>'
                continue
            tcs += (f'<a:tc{" gridSpan=" + chr(34) + str(c["span"]) + chr(34) if c.get("span") else ""}><a:txBody><a:bodyPr/><a:lstStyle/>{"".join(c["paras"])}</a:txBody>'
                    f'<a:tcPr marL="{CELL_MX}" marR="{CELL_MX}" marT="{r.get("my", CELL_MY)}" marB="{r.get("my", CELL_MY)}" anchor="ctr">'
                    f'{_border("lnL", None, 0)}{_border("lnR", None, 0)}{_border("lnT", *top)}{_border("lnB", *bot)}'
                    f'{_fill(c.get("fill"))}</a:tcPr></a:tc>')
        trs += f'<a:tr h="{round(r["h"])}">{tcs}</a:tr>'
    s.add(f'<p:graphicFrame><p:nvGraphicFramePr><p:cNvPr id="{s._id()}" name="{_attr(name)}"/><p:cNvGraphicFramePr>'
          f'<a:graphicFrameLocks noGrp="1"/></p:cNvGraphicFramePr><p:nvPr/></p:nvGraphicFramePr>'
          f'<p:xfrm><a:off x="{round(x)}" y="{round(y)}"/><a:ext cx="{round(sum(cols))}" '
          f'cy="{round(sum(r["h"] for r in rows))}"/></p:xfrm><a:graphic><a:graphicData '
          f'uri="http://schemas.openxmlformats.org/drawingml/2006/table"><a:tbl><a:tblPr firstRow="1"/>'
          f'<a:tblGrid>{grid}</a:tblGrid>{trs}</a:tbl></a:graphicData></a:graphic></p:graphicFrame>')


CELL_MX, CELL_MY = round(0.05 * EMU_IN), round(0.02 * EMU_IN)
COL_AIR = 0.08 * EMU_IN            # room a column keeps beyond its cell margins (0 under fit.calib.pad)
DENSE_MY = round(0.005 * EMU_IN)  # spec v2 dense tables only


# --- page furniture ------------------------------------------------------------------------------------------

def _family(txt):
    """Bar colour of the method family a badge names: letter A or number 1 is the first family (Goldman A-D)."""
    fams = _families()
    k = ord(txt[0].upper()) - 65 if txt[:1].isalpha() else int(txt) - 1 if txt.isdigit() else 0
    return fams[k % len(fams)][0]


def _badge(s, txt, cx, cy, d, fill):
    """Spec v2 section badge: a filled circle with a white letter or number (Goldman A-D, Morgan Stanley 1-4)."""
    bpt = max(round(d / PT * 0.55 * 2) / 2, 5)
    shape(s, f"Badge: {txt}", cx - d / 2, cy - d / 2, d, d, fill=fill, prst="ellipse", anchor="ctr",
          paras=[_p([_run(txt, bpt, THEME["white"], True)], "ctr", bpt)])


def _title_badge(s, sl, x, size):
    """Where a spec v2 slide `badge` goes and where the title then starts: (badge left, title x, diameter) or None.
    Profile badge {x, title_x, size} gives measured places (W, H); by default the badge takes the title's place and
    the title moves right."""
    if not (getattr(s, "v2", False) and sl.get("badge")):
        return None
    bd = (STYLE or {}).get("badge") or {}
    d = bd["size"] * s.h if bd.get("size") else 0.9 * size * PT
    bx = bd["x"] * W if "x" in bd else x
    nx = bd["title_x"] * W if bd.get("title_x") else x if "x" in bd else x + 1.3 * d
    return bx, nx, d


def _header(s, sl):
    if STYLE:
        return _styled_header(s, sl)
    t = THEME
    bdg = _title_badge(s, sl, MX, TITLE_PT)
    tx = bdg[1] if bdg else MX
    pt, lines = fit(sl["title"], MX + CW - tx, 2 * TITLE_PT * LINE * PT, TITLE_PT, TITLE_FLOOR, bold=True)
    h = len(lines) * pt * LINE * PT
    text(s, "Title", tx, TITLE_Y * s.h, MX + CW - tx, h, lines, pt, t["primary"], bold=True, anchor="b")
    if bdg:
        _badge(s, sl["badge"], bdg[0] + bdg[2] / 2, TITLE_Y * s.h + (_ASC + 0.358) * pt * PT, bdg[2], _family(sl["badge"]))
    y = TITLE_Y * s.h + h + 0.03 * EMU_IN
    if sl.get("subtitle"):
        spt, sub = fit(sl["subtitle"], CW, SUB_PT * LINE * PT, SUB_PT, SUB_FLOOR, bold=True)
        text(s, "Subtitle", MX, y, CW, spt * LINE * PT, sub, spt, t["accent"], bold=True)
        y += spt * LINE * PT
    y += 0.06 * EMU_IN
    line(s, "Header rule", MX, y, MX + CW, y, t["grey_light"], 0.75)
    return y + 0.14 * EMU_IN


def _source_notes(sl):
    """The source text and the other notes: a footnote that starts "Source:" joins the source line, never a second one."""
    strip = lambda v: re.sub(r"^\s*sources?:\s*", "", v or "", flags=re.I)
    src, notes = strip(sl.get("source")), []
    for n in sl.get("footnotes") or []:
        if re.match(r"\s*sources?:", n, re.I):
            src = f"{src} {strip(n)}".strip() if strip(n) not in src else src
        else:
            notes.append(n)
    return src, notes


def _notes(s, sl):
    """Source line, then the notes as written, bottom-aligned above the footer; returns the block's top."""
    if STYLE:
        return _styled_notes(s, sl)
    src, notes = _source_notes(sl)
    paras = [("Source: " + src, False)] if src else []
    paras += [(n, False) for n in notes]  # shown as written: the model marks them (1), (2)
    if not paras:
        return NOTES_BOTTOM * s.h
    for pt in [NOTE_PT - k * 0.5 for k in range(int((NOTE_PT - NOTE_FLOOR) * 2) + 1)]:
        wrapped = [(_wrap(p, pt, CW, b), b) for p, b in paras]
        n = sum(len(w) for w, _ in wrapped if w)
        if all(w for w, _ in wrapped) and n * pt * LINE * PT <= 0.16 * s.h:
            break
    else:
        raise ValueError("footnotes and source do not fit above the footer")
    h = n * pt * LINE * PT
    top = NOTES_BOTTOM * s.h - h
    shape(s, "Notes", MX, top, CW, h, anchor="b", paras=[
        _p([_run(ln, pt, THEME["grey_dark"], b)], "l", pt) for w, b in wrapped for ln in w])
    return top


def _footer(s, deck, page):
    if STYLE:
        return _styled_footer(s, deck, page)
    t, pt, y = THEME, 7.5, FOOT_RULE_Y * s.h
    line(s, "Footer rule", MX, y, MX + CW, y, t["grey_light"], 0.75)
    h, y = pt * LINE * PT, y + 0.07 * EMU_IN
    firm = deck.get("firm", "Kestrel Lane Advisory").upper()
    status = " | ".join(v for v in (deck.get("company"), deck.get("status"), deck.get("date")) if v)
    text(s, "Footer firm", MX, y, CW * 0.4, h, [firm], pt, t["primary"], bold=True)
    text(s, "Footer status", MX + CW * 0.3, y, CW * 0.4, h, [status], pt, t["grey"], algn="ctr")
    text(s, "Page number", MX + CW * 0.8, y, CW * 0.2, h, [str(page)], pt, t["grey_dark"], algn="r")


# --- house styles (render(style=...)) ----------------------------------------------------------------------------

STYLES = Path(__file__).parent / "styles"
_ASC = 0.19                                       # Arial: cap top sits ~0.19 em below the top of a 100% line box


def load_style(style):
    """A profile dict from a dict, a JSON path, or a bundled slug (firm_memory/styles/<slug>.json)."""
    if isinstance(style, dict):
        return style
    p = Path(style)
    if not p.exists():
        p = STYLES / f"{style}.json"
    if not p.exists():
        raise ValueError(f"unknown house style {style!r}")
    return json.loads(p.read_text())


def _faces(font):
    """Module values for a profile `font`: a family name (legacy: drawn and declared as named), or {title, body,
    render_substitute (one face, or {family: face}), width_scale, generic ("sans" | "serif")}. The pptx declares the
    real families; widths, cap position and line pitch follow the face LibreOffice draws (the substitute)."""
    if not isinstance(font, dict):
        w = _FACES.get(font, _FACES["Arial"])["w"]
        b = _FACES_BOLD.get(font if font in _FACES else "Arial")
        return {"theme": {"font": font}, "_AW": w, "_AWT": w, "bold": (b, b)}
    body = font.get("body", "Arial")
    title = font.get("title", body)
    sub = font.get("render_substitute") or {}
    subs = {f: sub.get(f, f) if isinstance(sub, dict) else sub for f in (title, body)}
    subs = {f: d for f, d in subs.items() if d != f}
    drawn = lambda f: _FACES.get(subs.get(f, f), _FACES["Arial"])
    bold = lambda f: _FACES_BOLD.get(subs.get(f, f) if subs.get(f, f) in _FACES else "Arial")
    return {"theme": {"font": body, "font_title": title, "font_pitch": "18" if font.get("generic") == "serif" else "34"},
            "_AW": drawn(body)["w"], "_AWT": drawn(title)["w"], "_ASC": drawn(title)["asc"],
            "_WSCALE": font.get("width_scale", 1.0), "_EXACT": max(drawn(body)["line"], drawn(title)["line"]) > LINE,
            "_SUBS": subs, "bold": (bold(body), bold(title))}


def _use_style(st, h):
    """Points the module's house constants at profile `st` for slide height `h`; returns the old values.
    Callers hold _RENDER_LOCK (render does), so concurrent renders never see another render's style."""
    keys = ("STYLE", "THEME", "MX", "CW", "TITLE_PT", "TITLE_FLOOR", "SUB_PT", "SUB_FLOOR", "BODY_PT", "BODY_FLOOR",
            "NOTE_PT", "NOTE_FLOOR", "CELL_MY", "_AW", "_AWT", "_ASC", "_WSCALE", "_EXACT", "_SUBS",
            "CELL_MX", "COL_AIR", "_AWB", "_AWTB", "_HEAD", "_AIR", "_TIGHT", "_CELL_LINES", "_PANELS", "_CONT",
            "_MIXED", "_LADDER")
    saved = {k: globals()[k] for k in keys}
    for role in ("header", "band"):
        colors = (st.get("grid") or {}).get(role)
        if colors is not None and (not isinstance(colors, dict) or not all(
                isinstance(colors.get(key), str) and re.fullmatch(r"[0-9A-Fa-f]{6}", colors[key])
                for key in ("fill", "text"))):
            raise ValueError(f"grid.{role} requires six-digit hex fill and text colors")
    face = _faces(st.get("font", "Arial"))
    notes_cal = ((st.get("fit") or {}).get("calib") or {}).get("notes")
    if notes_cal:  # opt-in (wave 5 AE): the notes at the house's measured anchor, type, leading, width and columns
        st = {**st, "notes": {**st["notes"], **notes_cal, "_cal": True}}
    pt = lambda frac: round(frac * h / PT * 2) / 2           # profile sizes are fractions of page height (em)
    mx = round(st.get("margin", 0.057) * W)
    body, note = pt(st["body"]["size"]), pt(st["notes"]["size"])
    shrink = st.get("fit") or {}  # opt-in: how far type may shrink before "does not fit" (shares of the house size)
    awb, awtb = face.pop("bold")
    cal, calib = shrink.get("calib"), {}
    if cal is not None:  # opt-in (wave 4 W): the fit model at measured values, not the default allowances
        rp_ = st["body"]["row_pitch"]
        bold = cal.get("bold", True)
        calib = dict(_AWB=awb if bold else None, _AWTB=awtb if bold else None, _HEAD=cal.get("headroom", 1.02),
                     _AIR=min(1.0, body / 9) if cal.get("air") == "type" else cal.get("air", 1.0),
                     _CELL_LINES=cal.get("cell_lines", 3), _PANELS=cal.get("panels", 6),
                     _CONT=cal.get("continue", False), _MIXED=cal.get("mixed"), _LADDER=cal.get("ladder"),
                     _TIGHT=max(rp_, cal["tight"]) if "tight" in cal and rp_ < LINE else None)
        if "pad" in cal:  # cell side padding in em of the house body size; the column allowance is folded into it
            calib.update(CELL_MX=round(cal["pad"] * body * PT), COL_AIR=0)
    globals().update(
        STYLE=st, THEME={**THEME, **face.pop("theme"), **st.get("palette", {})}, MX=mx, CW=W - 2 * mx, **face,
        TITLE_PT=pt(st["title"]["size"]), TITLE_FLOOR=pt(st["title"]["size"]) - 4,
        SUB_PT=pt(st.get("subtitle", st["title"])["size"]), SUB_FLOOR=pt(st.get("subtitle", st["title"])["size"]) - 2,
        BODY_PT=body, NOTE_PT=note,
        BODY_FLOOR=min(body, max(round(body * shrink["body"] * 2) / 2, 5)) if "body" in shrink else max(body - 2, 6),
        NOTE_FLOOR=min(note, max(round(note * shrink["notes"] * 2) / 2, 5)) if "notes" in shrink else max(note - 1.5, 5),
        CELL_MY=round(max((st["body"]["row_pitch"] - LINE) * body * PT / 2, 0.003 * EMU_IN)), **calib)
    return saved


def _case(txt, case):
    if case == "upper":
        return txt.upper()
    if case == "sentence":  # keep acronyms and words with inner capitals (DCF, WACC, McDonald)
        words = txt.split(" ")
        return " ".join(w if i == 0 or sum(c.isupper() for c in w) > 1 else w.lower() for i, w in enumerate(words))
    return txt


def _title_fit(*args):
    """fit() measured in the title's face."""
    body = globals()["_AW"], globals()["_AWB"]
    globals()["_AW"], globals()["_AWB"] = _AWT, _AWTB
    try:
        return fit(*args)
    finally:
        globals()["_AW"], globals()["_AWB"] = body


def _styled_header(s, sl):
    """Profile heading: fixed rules, a reserved logo block (fictional firm name or blank), an optional tag,
    the title at the measured cap-top, then the subtitle; returns where content may start."""
    st, t = STYLE, THEME
    hd, sub = st["title"], st.get("subtitle")
    x = hd.get("x", st.get("margin", 0.057)) * W
    w = hd.get("x1", 1 - st.get("margin", 0.057)) * W - x
    bdg = _title_badge(s, sl, x, TITLE_PT)
    if bdg:
        w, x = w - (bdg[1] - x), bdg[1]
    title = _case(sl["title"], hd.get("case"))
    top = hd["top"] * s.h
    # a rule under the heading (Goldman) is never crossed: the title shrinks within its floor, else the rule moves down
    under = [r["y"] * s.h for r in st.get("rules") or [] if r["y"] * s.h > top]
    limit = min(under) - 0.004 * s.h if under else None

    sub_gap = (sub or {}).get("gap", 0) * s.h
    if sub and sub.get("rule"):
        sub_gap = max(sub_gap, (sub["rule"][1] + 3) * PT)

    def layout(pt):
        lines = _title_fit(title, w, hd.get("max_lines", 2) * TITLE_PT * LINE * PT, pt, pt, hd.get("bold", True))[1]
        y = top - _ASC * pt * PT + len(lines) * pt * LINE * PT
        sub_ = None
        if sl.get("subtitle") and sub:
            y += sub_gap
            spt, sl_ = fit(_case(sl["subtitle"], sub.get("case")), w, sub.get("max_lines", 1) * SUB_PT * LINE * PT,
                           SUB_PT, SUB_FLOOR, sub.get("bold", False))
            sub_ = (y, spt, sl_)
            y += len(sl_) * spt * LINE * PT
        return pt, lines, sub_, y

    first = _title_fit(title, w, hd.get("max_lines", 2) * TITLE_PT * LINE * PT, TITLE_PT, TITLE_FLOOR,
                       hd.get("bold", True))[0]
    head = layout(first)
    if limit is not None and head[3] > limit:
        for pt in [first - k * 0.5 for k in range(1, int((first - TITLE_FLOOR) * 2) + 1)]:
            if layout(pt)[3] <= limit:
                head = layout(pt)
                break
    shift = max(head[3] - limit, 0) if limit is not None else 0  # the header band grows
    for i, r in enumerate(st.get("rules") or []):
        ry = r["y"] * s.h + (shift if r["y"] * s.h > top else 0)
        line(s, f"Header rule {i}", r["x0"] * W, ry, r["x1"] * W, ry, r["color"], r["pt"])
    lg = st.get("logo")
    if lg:  # the bank's mark is never drawn: the block stays blank or carries the deck's (fictional) firm name
        lx, ly, lw, lh = lg["x"] * W, lg["y"] * s.h, lg["w"] * W, lg["h"] * s.h
        name = (getattr(s, "deck", None) or {}).get("firm", "Kestrel Lane Advisory") if lg.get("text", "firm") else ""
        paras = None
        if name:
            try:
                fpt, fl = fit(name, lw, lh, max(lh / PT / LINE, 6), 5, bold=True)
                paras = [_p([_run(ln, fpt, lg.get("color", t["text"]), True)], lg.get("align", "l"), fpt) for ln in fl]
            except ValueError:
                pass  # too small for the name: the block stays blank
        shape(s, "Logo block", lx, ly, lw, lh, paras=paras, anchor="ctr")
    tg = st.get("tag")
    if tg:
        tpt = round(tg["size"] * s.h / PT * 2) / 2
        tw = text_w(tg["text"], tpt) + len(tg["text"]) * tg.get("spacing", 0) / 100 * PT + 0.05 * EMU_IN
        shape(s, "Tag", tg["x1"] * W - tw, tg["y"] * s.h, tw, tpt * LINE * PT, paras=[
            _p([_run(tg["text"], tpt, tg["color"]).replace(' dirty="0"', f' spc="{tg.get("spacing", 0)}" dirty="0"')],
               "r", tpt)])
    pt, lines, sub_, y = head
    text(s, "Title", x, top - _ASC * pt * PT, w, len(lines) * pt * LINE * PT, lines, pt, hd["color"],
         bold=hd.get("bold", True), italic=hd.get("italic", False), title=True)
    if bdg:  # centred on the first line's capitals
        _badge(s, sl["badge"], bdg[0] + bdg[2] / 2, top + 0.358 * pt * PT, bdg[2], _family(sl["badge"]))
    if sub_:
        sy, spt, sl_ = sub_
        if sub.get("rule"):
            ry = sy - sub_gap / 2
            line(s, "Subtitle rule", x, ry, x + w, ry, *sub["rule"])
        text(s, "Subtitle", x, sy, w, len(sl_) * spt * LINE * PT, sl_, spt, sub["color"], bold=sub.get("bold", False),
             italic=sub.get("italic", False))
    return max(y + 0.1 * EMU_IN * _AIR, st.get("content_top", 0) * s.h + shift)


def _styled_notes(s, sl):
    """Source and notes in the profile's type, as one list, a run-on paragraph, or 2 columns, bottom-aligned at
    notes.bottom; returns the content bottom."""
    nt = STYLE["notes"]
    floor = STYLE.get("content_bottom", nt["bottom"]) * s.h
    if (STYLE.get("fit") or {}).get("frame") == "notes":  # opt-in: the body runs down to this page's own notes
        floor = nt["bottom"] * s.h
    src, notes = _source_notes(sl)
    paras = (["Source: " + src] if src else []) + notes
    if not paras:
        return floor - 0.1 * EMU_IN * _AIR
    if nt.get("run_on"):
        paras = [paras[0], " ".join(paras[1:])] if src and len(paras) > 1 else [" ".join(paras)]
    x0, x1 = nt.get("x0", STYLE.get("margin", 0.057)) * W, nt.get("x1", 1 - STYLE.get("margin", 0.057)) * W
    if nt.get("reflow"):  # opt-in (HOR-r1): the notes end inside the body's right margin
        x1 = min(x1, (1 - STYLE.get("margin", 0.057)) * W)
    cols, gap = nt.get("columns", 1), 0.2 * EMU_IN
    lead = nt.get("pitch") or LINE  # opt-in (wave 5 AE): the house's notes leading, em
    if nt.get("reflow") or (nt.get("hang") and not nt.get("run_on")):
        h, pt, chunks, cw, hw = _reflow_notes(paras, x0, x1, cols, gap, lead, nt, s.h)
        if nt.get("single") and sum(map(bool, chunks)) > 1:
            h, pt, chunks, cw, hw = _single_notes(paras, x0, x1, lead, nt, h, pt) or (h, pt, chunks, cw, hw)
    else:
        cw, hw = (x1 - x0 - gap * (cols - 1)) / cols, 0
        for pt in [NOTE_PT - k * 0.5 for k in range(int((NOTE_PT - NOTE_FLOOR) * 2) + 1)]:
            wrapped = [_wrap(p, pt, cw) for p in paras]
            if not all(wrapped):
                continue
            flat = [ln for w in wrapped for ln in w]
            per = -(-len(flat) // cols)
            if per * pt * lead * PT <= nt.get("max_h", 0.16) * s.h:
                break
        else:
            raise ValueError("footnotes and source do not fit above the footer")
        h = per * pt * lead * PT
        chunks = [[("", ln) for ln in flat[c * per:(c + 1) * per]] for c in range(cols)]
    top = nt["bottom"] * s.h - h
    rule = (STYLE.get("footer") or {}).get("rule")
    if rule and top < rule["y"] * s.h < nt["bottom"] * s.h:  # too long for below the footer rule: sit above it
        top = rule["y"] * s.h - 0.04 * EMU_IN - h
    ft = STYLE.get("footer") or {}
    fy, px1 = ft.get("y", 1) * s.h, ft.get("page_x1", 1 - STYLE.get("margin", 0.057)) * W
    fh = round(ft.get("size", 0) * s.h / PT * 2) / 2 * LINE * PT
    if top < fy + fh and fy < top + h and nt.get("x1", 1 - STYLE.get("margin", 0.057)) * W > px1 - 0.12 * EMU_IN:  # page number about 0.1 in wide
        if nt.get("_cal") and not nt.get("_short"):  # opt-in (wave 5 AE): wrap short of the page number, as banks do
            return _styled_notes_short(s, sl, (px1 - 0.25 * EMU_IN) / W)
        raise ValueError("notes do not fit: they would cover the page number")
    para = lambda ln: _p([_run(ln, pt, nt["color"], italic=nt.get("italic", False))], "l", pt, line=nt.get("pitch"))
    for c, chunk in enumerate(chunks):
        if chunk:
            cx = x0 + c * (cw + gap)
            sfx = "" if c == 0 else f" {c + 1}"
            if hw:  # hanging labels in their own column, on the first line of each note
                shape(s, "Notes labels" + sfx, cx, top, hw, h, anchor="t", paras=[para(lab) for lab, _ in chunk])
            shape(s, "Notes" + sfx, cx + hw, top, cw - hw, h, anchor="t", paras=[para(ln) for _, ln in chunk])
    return min(top, floor) - 0.1 * EMU_IN * _AIR


_HANG = re.compile(r"^(Sources?:|Notes?:|\(\d+\)|\d+\.|\d+\))\s+(.*)$", re.S)


def _reflow_notes(paras, x0, x1, cols, gap, lead, nt, page_h):
    """Opt-in (HOR-r1) notes layout: (height, pt, [[(label, line)] per column], column width, label width).
    Columns break only between whole notes; the fewest columns (up to `cols`) that fit max_h at the largest size;
    with `hang`, a leading label (Source:, Note:, (1), 1.) sits in a label column and its text wraps beside it."""
    split = [(m.group(1), m.group(2)) if nt.get("hang") and (m := _HANG.match(p)) else ("", p) for p in paras]
    for pt in [NOTE_PT - k * 0.5 for k in range(int((NOTE_PT - NOTE_FLOOR) * 2) + 1)]:
        hw = max((text_w(lab, pt) for lab, _ in split if lab), default=0)
        hw = hw + 0.08 * EMU_IN if hw else 0
        lays = {}
        for n in range(cols, 0, -1):
            cw = (x1 - x0 - gap * (n - 1)) / n
            wrapped = [_wrap(t, pt, cw - hw) for _, t in split]
            if not all(wrapped):
                continue
            blocks = [[(lab if i == 0 else "", ln) for i, ln in enumerate(w)] for (lab, _), w in zip(split, wrapped)]
            target = -(-sum(map(len, blocks)) // n)
            chunks = [[]]
            for b in blocks:  # whole notes only; a new column once this one has reached its share
                if chunks[-1] and len(chunks[-1]) + len(b) > target and len(chunks) < n:
                    chunks.append([])
                chunks[-1].extend(b)
            lays[n] = (max(map(len, chunks)) * pt * lead * PT, pt, chunks, cw, hw)
        # fewer columns only when no taller than the profile's count (HOR-r1 D1: a taller block shrinks the body)
        ok = [n for n in sorted(lays) if lays[n][0] <= nt.get("max_h", 0.16) * page_h
              and (cols not in lays or lays[n][0] <= lays[cols][0] + 1)]
        if ok:
            return lays[ok[0]]
    raise ValueError("footnotes and source do not fit above the footer")


def _single_notes(paras, x0, x1, lead, nt, h, pt):
    """Opt-in (HOR-r3) `notes.single`: the notes as one column (Morgan Stanley prints one) in no more height than the
    columns took, at the largest size down to `single` x their size; None if none fits."""
    split = [(m.group(1), m.group(2)) if nt.get("hang") and (m := _HANG.match(p)) else ("", p) for p in paras]
    for q in [pt - k * 0.5 for k in range(int(pt * (1 - nt["single"]) * 2) + 1)]:
        hw = max((text_w(lab, q) for lab, _ in split if lab), default=0)
        hw = hw + 0.08 * EMU_IN if hw else 0
        wrapped = [_wrap(t, q, x1 - x0 - hw) for _, t in split]
        if all(wrapped) and sum(map(len, wrapped)) * q * lead * PT <= h + 1:
            chunk = [(lab if i == 0 else "", ln) for (lab, _), w in zip(split, wrapped) for i, ln in enumerate(w)]
            return sum(map(len, wrapped)) * q * lead * PT, q, [chunk], x1 - x0, hw
    return None


def _styled_notes_short(s, sl, x1):
    global STYLE
    saved = STYLE
    STYLE = {**STYLE, "notes": {**STYLE["notes"], "x1": x1, "_short": True}}
    try:
        return _styled_notes(s, sl)
    finally:
        STYLE = saved


def _styled_footer(s, deck, page):
    ft, t = STYLE["footer"], THEME
    if ft.get("band"):
        shape(s, "Footer band", 0, ft["band"]["y"] * s.h, W, s.h - ft["band"]["y"] * s.h, fill=ft["band"]["color"])
        s.parts.insert(0, s.parts.pop())  # behind everything
    if ft.get("rule"):
        r = ft["rule"]
        line(s, "Footer rule", r.get("x0", MX / W) * W, r["y"] * s.h, r.get("x1", 1 - MX / W) * W, r["y"] * s.h,
             r["color"], r["pt"])
    pt = round(ft["size"] * s.h / PT * 2) / 2
    y, h = ft["y"] * s.h, pt * LINE * PT
    left = (deck.get("firm", "Kestrel Lane Advisory").upper() if ft.get("text", "firm") == "firm" else "")
    if left:
        text(s, "Footer firm", MX, y, CW * 0.5, h, [left], pt, ft["color"])
    x1 = ft.get("page_x1", 1 - MX / W) * W
    nw = text_w(str(page), pt) + 0.04 * EMU_IN
    text(s, "Page number", x1 - nw, y, nw, h, [str(page)], pt, ft["color"], algn="r")
    if ft.get("page_bar"):  # a short vertical bar beside the page number ("left": before it, else after it)
        bx = x1 + 0.06 * EMU_IN if ft["page_bar"] != "left" else x1 - nw - 0.12 * EMU_IN
        line(s, "Page bar", bx, y - 0.02 * EMU_IN, bx, y + h, t.get("grey", "8C8C8C"), 0.75)


# --- football field ------------------------------------------------------------------------------------------

def _num(v):
    return float(str(v).replace(",", "").replace("$", "").replace("%", "").replace("x", ""))


def _known(v):
    """False for "n.a." and other non-numbers the spec allows; such values used to crash float()."""
    try:
        _num(v)
        return True
    except (TypeError, ValueError):
        return False


def _fmt(fmt):
    m = re.fullmatch(r"(\D*)0(?:\.(0+))?(\D*)", fmt or "0.00")
    if not m:
        raise ValueError(f"unsupported axis format {fmt!r}")
    pre, dec, suf = m.group(1), len(m.group(2) or ""), m.group(3)
    return lambda v: f"{pre}{_num(v):,.{dec}f}{suf}"


def _numfmt(fmt):
    """The axis/value formatter, with the profile's figure spacing ("$ 15.04") when it asks for it."""
    f = _fmt(fmt)
    return (lambda v: _spaced(f(v))) if ((STYLE or {}).get("numbers") or {}).get("space") else f


_NUM_IN = re.compile(r"\d[\d,]*(?:\.\d+)?")


_PRICE = r"(?:\d+|\d{1,3}(?:,\d{3})+)(?:\.\d+)?"


def reference_price_cells(label, value, axis_format=None):
    """Move an exact currency amount into its own cell, preserving role, date and cash terms."""
    match = re.fullmatch(
        rf"([^$€£]+?)\s*:?\s+((?:[A-Z]{{1,3}})?[$€£]\s?({_PRICE}))"
        r"(\s+\([^()$€£]+\))?(\s+cash)?", label)
    if not match or not re.fullmatch(_PRICE, str(value)) or match[3].replace(",", "") != str(value).replace(",", ""):
        return [label, value]
    unit = re.sub(r"[\s0.]", "", axis_format or "")
    if unit and not match[2].startswith(unit):
        return [label, value]
    return [match[1] + (match[4] or ""), match[2] + (match[5] or "")]


def _shows(label, value):
    """True when `label` already prints the number of `value` (a printed value such as "$ 16.50"), compared at the
    value's printed precision: "Offer: $ 16.50" shows "16.50", "Median: 41%" does not show "40%"."""
    m = _NUM_IN.search(value or "")
    if not m:
        return False
    v = m.group(0).replace(",", "")
    dec = len(v.split(".")[1]) if "." in v else 0
    return any(round(float(n.replace(",", "")), dec) == round(float(v), dec) for n in _NUM_IN.findall(label or ""))


def _dedupe():
    """Opt-in (HOR-r1): a label that already shows its value is drawn alone."""
    return bool(((STYLE or {}).get("labels") or {}).get("dedupe"))


def _label(label, value):
    """`label: value`, or the label alone when it already shows the value and dedupe is on."""
    return label if _dedupe() and _shows(label, value) else f"{label}: {value}"


def _echoes():
    """Opt-in (HOR-r3): a label that only repeats one already printed nearby is not drawn a second time."""
    return bool(((STYLE or {}).get("labels") or {}).get("echo"))


_norm = lambda t: re.sub(r"[\s:]+", " ", str(t or "")).strip().lower()


def _line_echo(m, lines):
    """A row marker whose label and value a reference line already prints (Morgan Stanley's 1M VWAP)."""
    return _echoes() and any(_norm(ln["label"]) == _norm(m["label"]) and _known(ln["value"])
                             and _num(ln["value"]) == _num(m["value"]) for ln in lines or [])


def _unecho(sl):
    """Opt-in (HOR-r3): a panel title that repeats the slide title is dropped; a table's first header cell that
    repeats its panel title is left blank (the title already names the column)."""
    def one(p):
        if p.get("title") and _norm(p["title"]) == _norm(sl.get("title")):
            p = dict(p, title="")
        if p.get("kind") == "table" and p.get("title") and p.get("columns") and _norm(p["columns"][0]) == _norm(p["title"]):
            p = dict(p, columns=[""] + list(p["columns"][1:]))
        return p
    out = dict(sl, panels=[one(p) for p in sl.get("panels") or []])
    if (sl.get("side") or {}).get("panels"):
        out["side"] = dict(sl["side"], panels=[one(p) for p in sl["side"]["panels"]])
    return out


def _families():
    t = THEME
    if STYLE and STYLE.get("families"):
        return [tuple(c) for c in STYLE["families"]]
    return [(t["primary"], t["primary_mid"]), (t["accent"], t["accent_light"])]


def _line_style(emph):
    """(colour, pt, dash) of a reference line, from the profile when it has one."""
    t = THEME
    color, pt, dash = (t["primary"] if emph else t["grey_dark"]), (1.5 if emph else 0.75), "dash"
    if STYLE and STYLE.get("reference_line"):
        rl = STYLE["reference_line"]
        color, pt, dash = rl["emphasis_color"] if emph else rl["color"], rl.get("pt", 0.75) * (1.5 if emph else 1), rl.get("dash", "dash")
    return color, pt, dash


def _football_columns(s, sl, top, bottom):
    """Spec v2 football field with `columns` (Goldman Sachs img005): Methodology | bar | Comments. A header pill over
    each column; per row a badge, the method in bold with its basis beside it, a bar with its end values and square-
    bullet `comments`; a rule under each row; reference groups get a rotated band; no axis or gridlines; reference
    lines run the full height, labelled underneath. A lettered badge also picks the row's bar colour (A = first
    family), as Goldman colours each method."""
    t, cols = THEME, sl["columns"]
    ax = sl["axis"]
    lo, hi = float(ax["min"]), float(ax["max"])
    if hi <= lo:
        raise ValueError("axis needs max > min")
    f = _numfmt(ax.get("format"))
    Z = lambda a, b: (MX + a * CW, (b - a) * CW)          # zones as fractions of the content width (img005)
    (bdx, bdw), (bnx, bnw), (mx, mw), (sx, sw), (cx, cw), (kx, kw) = (
        Z(0, .05), Z(.062, .082), Z(.088, .21), Z(.215, .34), Z(.35, .54), Z(.55, 1.0))
    pill_h, pt = 0.032 * s.h, BODY_PT
    lh = pt * LINE * PT
    for name, x, w in ((cols.get("method"), mx, sx + sw - mx), (cols.get("chart"), cx, cw), (cols.get("comments"), kx, kw)):
        if name:
            hpt, hl = fit(name, w - 0.1 * EMU_IN, pill_h, pt + 1, BODY_FLOOR, bold=True)
            shape(s, f"Column header: {name}", x, top, w, pill_h, fill=t["primary"], prst="roundRect", anchor="ctr",
                  paras=[_p([_run(ln, hpt, t["white"], True)], "ctr", hpt) for ln in hl])
    lines = [ln for ln in sl.get("lines") or [] if _known(ln["value"])]
    rows_top, rows_bottom = top + pill_h + 0.08 * EMU_IN, bottom - (2 * lh if lines else 0)
    rows = [(g, r) for g in sl["groups"] for r in g["rows"]]
    if not rows:
        raise ValueError("football field has no rows")
    pitch = (rows_bottom - rows_top) / len(rows)
    pad = 0.55 * EMU_IN                                   # room for end values inside the chart column
    X = lambda v: cx + pad + (_num(v) - lo) / (hi - lo) * (cw - 2 * pad)
    bar_h = min((STYLE.get("bar_height") if STYLE else None) or 0.5, 0.8) * pitch
    ref_c = tuple(STYLE["reference_family"]) if STYLE and STYLE.get("reference_family") else (t["grey_light"], t["grey"])
    fams, fam, y = _families(), 0, rows_top
    for gi, g in enumerate(sl["groups"]):
        if not g["rows"]:
            continue
        ref = g.get("reference")
        if ref:
            gh = pitch * len(g["rows"])
            bpt, bl = fit(g["name"], gh - 0.08 * EMU_IN, bnw, pt, 6, bold=True)
            shape(s, f"Band: {g['name']}", bnx, y + 0.04 * EMU_IN, bnw, gh - 0.08 * EMU_IN, fill=t["grey_faint"],
                  anchor="ctr", vert="vert270", paras=[_p([_run(ln, bpt, t["grey_dark"], True, True)], "ctr", bpt) for ln in bl])
        for r in g["rows"]:
            cy = y + pitch / 2
            bar_c = ref_c[0] if ref else _family(r["badge"]) if r.get("badge") else fams[fam % len(fams)][0]
            if r.get("badge"):
                _badge(s, r["badge"], bdx + bdw / 2, cy, min(0.045 * s.h, 0.7 * pitch, bdw), bar_c)
            for name, x, w, txt, bold in (("Label", mx, mw, r["label"], True), ("Basis", sx, sw, r.get("basis"), False)):
                if txt:
                    lpt, ll = fit(txt, w - 0.05 * EMU_IN, pitch - 0.06 * EMU_IN, pt, BODY_FLOOR, bold=bold)
                    text(s, f"{name}: {r['label']}", x, cy - len(ll) * lpt * LINE * PT / 2, w, len(ll) * lpt * LINE * PT,
                         ll, lpt, t["text"], bold=bold)
            if not (_known(r["low"]) and _known(r["high"])):
                _open_range(s, r, cy, bar_h, X, f, cx + pad, bar_c, t["text"])
            else:
                bx0, bx1 = X(r["low"]), X(r["high"])
                if bx1 < bx0:
                    raise ValueError(f"{r['label']}: low above high")
                shape(s, f"Bar: {r['label']}", bx0, cy - bar_h / 2, max(bx1 - bx0, 0.02 * EMU_IN), bar_h, fill=bar_c)
                for v, xx, al in ((r["low"], bx0 - 0.04 * EMU_IN, "r"), (r["high"], bx1 + 0.04 * EMU_IN, "l")):
                    vw = text_w(f(v), pt, True) + 0.02 * EMU_IN
                    text(s, f"Value: {r['label']} {v}", xx - vw if al == "r" else xx, cy - lh / 2, vw, lh, [f(v)], pt,
                         t["text"], bold=True, algn=al, anchor="ctr")
            com = r.get("comments") or []
            if com:
                cpt, ind = pt - 0.5, 0.16 * EMU_IN
                for cpt in [cpt - k * 0.5 for k in range(4)]:
                    wrapped = [_wrap(c, cpt, kw - ind) for c in com]
                    n = sum(len(w) for w in wrapped if w)
                    if all(wrapped) and n * cpt * LINE * PT <= pitch - 0.06 * EMU_IN:
                        break
                else:
                    raise ValueError(f"comments for {r['label']!r} do not fit")
                clh = cpt * LINE * PT
                cy0 = cy - n * clh / 2
                shape(s, f"Comments: {r['label']}", kx, cy0, kw, n * clh, paras=[
                    _p([_run(ln, cpt, t["text"])], "l", cpt, ind) for w in wrapped for ln in w])
                for i, w in enumerate(wrapped):
                    text(s, f"Comment mark: {r['label']} {i}", kx, cy0, ind, clh, ["\u25a0"], cpt * 0.7, t["primary"],
                         anchor="ctr")
                    cy0 += len(w) * clh
            for x, w in ((mx, sx + sw - mx), (kx, kw)):
                line(s, f"Row rule: {r['label']}", x, y + pitch, x + w, y + pitch, t["grey"], 0.75)
            fam += 0 if ref or r.get("badge") else 1
            y += pitch
    for ln in lines:
        color, lpt_, dash = _line_style(ln.get("emphasis"))
        line(s, f"Line: {ln['label']}", X(ln["value"]), top + pill_h, X(ln["value"]), rows_bottom, color, lpt_, dash)
        lab = _label(ln['label'], f(ln['value']))
        lw = text_w(lab, pt, True) + 0.04 * EMU_IN
        text(s, f"Line label: {ln['label']}", X(ln["value"]) + 0.03 * EMU_IN, rows_bottom + 0.04 * EMU_IN, lw, lh, [lab],
             pt, color if ln.get("emphasis") else t["text"], bold=True)


def _bars(s, sl, top, bottom):
    """Spec v2 `bars` layout (Goldman Sachs precedents, img008): one column per deal coloured by its `group`, its value
    on top, a legend, horizontal median/mean `lines` over a run of columns (`from`..`to`, 0-based) and `rows` of deal
    facts centred under the columns."""
    t = THEME
    f = _numfmt(sl.get("format"))
    bars, rows = sl.get("bars") or [], sl.get("rows") or []
    if not bars or not all(_known(b["value"]) and _num(b["value"]) >= 0 for b in bars) or not any(
            _num(b["value"]) for b in bars):
        raise ValueError("bars need one known, non-negative value each, not all zero")
    if any(len(r["cells"]) != len(bars) for r in rows):
        raise ValueError("each bars row needs one cell per bar")
    groups = list(dict.fromkeys(b.get("group", "") for b in bars))
    fams = _families()
    colour = {g: fams[i % len(fams)][0] for i, g in enumerate(groups)}
    for pt in [BODY_PT - k * 0.5 for k in range(int((BODY_PT - BODY_FLOOR) * 2) + 1)]:
        lh = pt * LINE * PT
        label_w = min(max([text_w(w, pt, True) for r in rows for w in r["label"].split()]
                          + [text_w(w, pt, True) + 0.2 * EMU_IN for g in groups for w in g.split()] + [0]) + 0.2 * EMU_IN,
                      0.2 * CW)
        slot = (CW - label_w) / len(bars)
        cells = [[_wrap(c, pt, slot - 0.08 * EMU_IN) for c in r["cells"]] for r in rows]
        labels = [_wrap(r["label"], pt, label_w - 0.1 * EMU_IN, True) for r in rows]
        if all(labels) and all(all(c) for c in cells):
            hs = [max([len(l)] + [len(c) for c in cs]) * lh + 0.14 * EMU_IN for l, cs in zip(labels, cells)]
            if bottom - top - sum(hs) > 0.4 * (bottom - top):
                break
    else:
        raise ValueError("bars rows do not fit")
    ax0 = MX + label_w
    base = bottom - sum(hs) - 0.1 * EMU_IN
    if any(text_w(f(b["value"]), pt, True) > slot + 0.2 * EMU_IN for b in bars):
        raise ValueError("bar values do not fit their columns")
    k = (base - top - 1.6 * lh) / max(_num(b["value"]) for b in bars)
    line(s, "Bars axis", ax0, base, MX + CW, base, t["grey"], 0.75)
    lns = [dict(ln, _i0=ln.get("from", 0), _i1=ln.get("to", len(bars) - 1), _y=base - _num(ln["value"]) * k)
           for ln in sl.get("lines") or [] if _known(ln["value"])]
    for ln in lns:
        ln["_x0"], ln["_x1"] = ax0 + (ln["_i0"] + 0.05) * slot, ax0 + (ln["_i1"] + 0.95) * slot
    half, clear = 2.25 * PT / 2, 0.02 * EMU_IN
    boxes, cols = [], []                                    # value labels and columns: line labels keep off them
    for i, b in enumerate(bars):
        bh = _num(b["value"]) * k
        bx, bw = ax0 + (i + 0.175) * slot, 0.65 * slot
        shape(s, f"Column {i}", bx, base - bh, bw, bh, fill=colour[b.get("group", "")])
        cols.append((bx, base - bh, bx + bw, base))
        # a median line never strikes a value: the value goes under the line if the column leaves room, else over it
        vy = base - bh - lh - 0.03 * EMU_IN
        for ly in sorted((ln["_y"] for ln in lns if ln["_i0"] <= i <= ln["_i1"]), reverse=True):
            if ly - half - clear < vy + lh and vy < ly + half + clear:
                below = ly + half + clear
                vy = below if below + lh <= base - bh - 0.01 * EMU_IN else ly - half - clear - lh
        vw = text_w(f(b["value"]), pt, True) + 0.04 * EMU_IN
        boxes.append((bx + bw / 2 - vw / 2, vy, bx + bw / 2 + vw / 2, vy + lh))
        text(s, f"Column value {i}", bx - 0.1 * EMU_IN, vy, bw + 0.2 * EMU_IN, lh, [f(b["value"])], pt, t["text"],
             bold=True, algn="ctr")
    emph_c = ((STYLE or {}).get("bars") or {}).get("emphasis_color") or _line_style(True)[0]
    hit = lambda a, c: a[0] < c[2] and c[0] < a[2] and a[1] < c[3] and c[1] < a[3]
    for ln in lns:
        lx0, lx1, ly = ln["_x0"], ln["_x1"], ln["_y"]
        stroke, lab_c = ((emph_c, emph_c) if ln.get("emphasis") else
                         (t["accent_light"], colour[ln["group"]]) if ln.get("group") in colour else (t["grey"], t["grey_dark"]))
        line(s, f"Bars line: {ln['label']}", lx0, ly, lx1, ly, stroke, 2.25)
    for ln in lns:  # each label beside its own line, sliding left from the line's end until it is clear of everything
        lx0, lx1, ly = ln["_x0"], ln["_x1"], ln["_y"]
        lab_c = emph_c if ln.get("emphasis") else colour.get(ln.get("group"), t["grey_dark"])
        lab = _label(ln['label'], f(ln['value']))
        lw = text_w(lab, pt, True) + 0.04 * EMU_IN
        others = [(o["_x0"], o["_y"] - half, o["_x1"], o["_y"] + half) for o in lns if o is not ln]
        steps = max(int((lx1 - lx0 - lw) / (slot / 4)), 0) + 1
        cands = [(lx1 - lw - j * slot / 4, y) for y in (ly - half - clear - lh, ly + half + clear,
                                                       ly - half - 2 * clear - 2 * lh) for j in range(steps)]
        ok = [c for c in cands if c[1] >= top and not any(hit((c[0], c[1], c[0] + lw, c[1] + lh), o)
                                                          for o in boxes + cols + others)]
        x, y = (ok or cands)[0]
        boxes.append((x, y, x + lw, y + lh))
        text(s, f"Bars line label: {ln['label']}", x, y, lw, lh, [lab], pt, lab_c, bold=True, algn="r",
             fill=None if ok else t["white"])
    ly = top
    for g in groups:
        if g:
            gl = _wrap(g, pt, label_w - 0.3 * EMU_IN, True)
            if not gl:
                raise ValueError(f"bars legend {g!r} does not fit")
            shape(s, f"Legend swatch: {g}", MX, ly + 0.02 * EMU_IN, 0.14 * EMU_IN, 0.14 * EMU_IN, fill=colour[g])
            text(s, f"Legend: {g}", MX + 0.2 * EMU_IN, ly, label_w - 0.2 * EMU_IN, len(gl) * lh, gl, pt, colour[g],
                 bold=True)
            ly += len(gl) * lh + 0.08 * EMU_IN
    y = base + 0.1 * EMU_IN
    for r, l, cs, h in zip(rows, labels, cells, hs):
        text(s, f"Bars row: {r['label']}", MX, y, label_w, h, l, pt, t["text"], bold=True, anchor="ctr")
        for i, c in enumerate(cs):
            text(s, f"Bars cell: {r['label']} {i}", ax0 + i * slot, y, slot, h, c, pt, t["text"], algn="ctr", anchor="ctr")
        y += h
        line(s, f"Bars rule: {r['label']}", MX, y, MX + CW, y, t["grey_light"], 0.75)


def _merge_lines(lines, X, near=0.05 * EMU_IN):
    """Opt-in (HOR-r2): sorted reference lines, with each pair drawn closer than `near` (they read as one stroke)
    folded into one line at the lower value that carries the other in `_also`. Groups of 3 or more stay as they are;
    no value is changed."""
    close = [abs(X(b["value"]) - X(a["value"])) < near for a, b in zip(lines, lines[1:])]
    out, i = [], 0
    while i < len(lines):
        if i < len(close) and close[i] and not (i and close[i - 1]) and not (i + 1 < len(close) and close[i + 1]):
            a, b = lines[i], lines[i + 1]
            out.append(dict(a, _also=b, emphasis=a.get("emphasis") or b.get("emphasis")))
            i += 2
        else:
            out.append(lines[i])
            i += 1
    return out


def _football_field(s, sl, top, bottom, horizontal_bands=False, strip=None, v2=False):
    t = THEME
    ax = sl["axis"]
    lo, hi, step = float(ax["min"]), float(ax["max"]), float(ax["step"])
    if hi <= lo or step <= 0:
        raise ValueError("axis needs max > min and step > 0")
    f = _numfmt(ax.get("format"))
    band_w = (1.35 if horizontal_bands else 0.28) * EMU_IN
    label_x = MX + band_w + 0.1 * EMU_IN
    # Preserve row label space when widening method bands.
    label_w = 0.29 * W - (MX + 0.28 * EMU_IN + 0.1 * EMU_IN)
    pad = 0.6 * EMU_IN                                    # room for end labels at the axis extremes
    x0, x1 = MX + label_w + band_w + 0.1 * EMU_IN + pad, MX + CW - pad
    k = (x1 - x0) / (hi - lo)
    X = lambda v: x0 + (_num(v) - lo) * k
    badges = v2 and any(r.get("badge") for g in sl["groups"] for r in g["rows"])
    bd_d = ((STYLE or {}).get("badge") or {}).get("row_size", 0.2 * EMU_IN / s.h) * s.h
    if badges:  # spec v2 row badges sit between the band and the label (Morgan Stanley A-C, 1-4)
        label_x, label_w = label_x + bd_d + 0.06 * EMU_IN, label_w - bd_d - 0.06 * EMU_IN
    callouts = []
    knock = bool(v2 or STYLE)  # labels knock out the lines under them (white ground, drawn last), as banks do

    # reference-line labels at the top, in as many tiers as needed to avoid collisions
    lpt = 7.5
    tier_h = 2 * lpt * LINE * PT
    lines = sorted((ln for ln in sl.get("lines") or [] if _known(ln["value"])), key=lambda ln: _num(ln["value"]))
    if ((STYLE or {}).get("lines") or {}).get("merge"):
        lines = _merge_lines(lines, X)
    gap = 0.05 * EMU_IN
    clamp = lambda bx, w: min(max(bx, x0 - pad), x1 + pad - w)

    def _two(ln):  # label over value; the label alone when it already shows the value (opt-in dedupe)
        if ln.get("_also"):  # opt-in merged pair: one item per line, each as it would print alone
            return [_label(o["label"], f(o["value"])) for o in (ln, ln["_also"])]
        if v2:
            cells = reference_price_cells(ln["label"], ln["value"], ax.get("format"))
            if cells[0] != ln["label"]:
                return cells
        return [ln["label"]] if _dedupe() and _shows(ln["label"], f(ln["value"])) else [ln["label"], f(ln["value"])]

    def options(ln):
        """(left, width, tier, align) candidates: centred, then beside the line on either side; lower tiers first."""
        w = max(text_w(t_, lpt, True) for t_ in _two(ln)) + 0.06 * EMU_IN
        x = X(ln["value"])
        for tier in range(3):
            for bx, al in ((x - w / 2, "ctr"), (x - gap - w, "r"), (x + gap, "l")):
                yield clamp(bx, w), w, tier, al

    def ok(c, x, placed):
        bx, w, tier, _ = c
        for (pbx, pw, pt_, _), px in placed:
            if pt_ == tier and bx < pbx + pw and pbx < bx + w:
                return False                                  # boxes overlap
            if (pt_ > tier and bx <= px <= bx + w) or (tier > pt_ and pbx <= x <= pbx + pw):
                return False                                  # a taller line would cross this label
        return True

    def place(i, placed):
        if i == len(lines):
            return placed
        x = X(lines[i]["value"])
        for c in options(lines[i]):
            if ok(c, x, placed) and (done := place(i + 1, placed + [(c, x)])):
                return done
        return None

    placed = place(0, [])
    if placed is None:
        raise ValueError("reference-line labels do not fit above the chart")
    tiers = max((c[2] for c, _ in placed), default=-1) + 1
    rows_top = top + tiers * tier_h + (0.06 * EMU_IN if tiers else 0)
    placed = [(c, ln) for (c, _), ln in zip(placed, lines)]
    for (bx, w, tier, al), ln in placed:
        color = t["primary"] if ln.get("emphasis") else t["grey_dark"]
        if STYLE and STYLE.get("reference_line"):
            color = STYLE["reference_line"]["emphasis_color" if ln.get("emphasis") else "color"]
        text(s, f"Line label: {ln['label']}", bx, rows_top - (tier + 1) * tier_h - 0.04 * EMU_IN, w, tier_h,
             _two(ln), lpt, color, bold=True, algn=al, anchor="b")

    tick_h = 8 * LINE * PT + 0.08 * EMU_IN
    if strip:
        strip_rh = 7.5 * LINE * PT + 2 * CELL_MY + 0.02 * EMU_IN
        bottom -= strip_rh * len(strip["rows"])        # the strip's header row takes the tick labels' place
        tick_h = strip_rh + 0.04 * EMU_IN
    axis_y = bottom - tick_h
    rows = [(g, gi, r) for gi, g in enumerate(sl["groups"]) for r in g["rows"]]
    if not rows:
        raise ValueError("football field has no rows")
    pitch = (axis_y - rows_top) / len(rows)
    # marker labels go above the bar and alt labels below; reserve room only if some row has them, shrinking to fit
    has_m = any(not _line_echo(m, sl.get("lines")) for _, _, r in rows for m in r.get("markers") or [])
    has_a = any(r.get("alt") for _, _, r in rows)
    for spt in (7, 6.5, 6):
        small = spt * LINE * PT
        bar_h = min(STYLE["bar_height"] * pitch if STYLE and STYLE.get("bar_height") else 0.3 * EMU_IN,
                    pitch - (has_m + has_a) * small - 0.04 * EMU_IN)
        if bar_h >= 0.08 * EMU_IN:
            break
    else:
        raise ValueError(f"{len(rows)} football-field rows do not fit")

    # gridlines and axis
    n_ticks = round((hi - lo) / step)
    for i in range(n_ticks + 1):
        v = lo + i * step
        line(s, f"Gridline {v:g}", X(v), rows_top, X(v), axis_y, t["grey_faint"], 0.5)
        if strip:
            continue
        lw = text_w(f(v), 8) + 0.1 * EMU_IN
        text(s, f"Tick {v:g}", X(v) - lw / 2, axis_y + 0.06 * EMU_IN, lw, 8 * LINE * PT, [f(v)], 8, t["grey_dark"],
             algn="ctr")
    line(s, "Axis", x0, axis_y, x1, axis_y, t["grey"], 0.75)

    families = _families()
    y = rows_top
    foreground = []
    fam = 0
    for gi, g in enumerate(sl["groups"]):
        if not g["rows"]:
            continue
        ref = g.get("reference")
        bar_c, mark_c = (t["grey_light"], t["grey"]) if ref else families[fam % len(families)]
        if ref and STYLE and STYLE.get("reference_family"):
            bar_c, mark_c = STYLE["reference_family"]
        fam += 0 if ref else 1
        gh = pitch * len(g["rows"])
        if y > rows_top:
            line(s, f"Group rule {gi}", MX, y, MX + CW, y, t["grey_light"], 0.5)
        box = (gh - 0.08 * EMU_IN, band_w - 0.04 * EMU_IN)
        if horizontal_bands:
            box = box[::-1]
        bpt, blines = fit(g["name"], *box, 8, 6, bold=True)
        shape(s, f"Band: {g['name']}", MX, y + 0.04 * EMU_IN, band_w, gh - 0.08 * EMU_IN,
              fill=(bar_c if STYLE else t["grey"] if ref else t["primary"]), anchor="ctr", vert=None if horizontal_bands else "vert270",
              paras=[_p([_run(ln, bpt, t["white"], True)], "ctr", bpt) for ln in blines])
        txt_c = t["grey_dark"] if ref else t["text"]
        for r in g["rows"]:
            cy = y + pitch / 2
            if badges and r.get("badge"):
                _badge(s, r["badge"], MX + band_w + 0.1 * EMU_IN + bd_d / 2, cy, min(bd_d, 0.8 * pitch), bar_c)
            if v2 and r.get("callout") and _known(r["low"]) and _known(r["high"]):
                callouts.append((r, cy))
            # row label and basis
            lpt_, ll = fit(r["label"], label_w, 9 * LINE * PT, 9, 7, bold=True)
            bl, bpt_ = [], 7
            if r.get("basis"):
                bpt_, bl = fit(r["basis"], label_w, pitch - lpt_ * LINE * PT - 0.04 * EMU_IN, 7, 6)
            bh = lpt_ * LINE * PT + len(bl) * bpt_ * LINE * PT
            shape(s, f"Label: {r['label']}", label_x, cy - bh / 2, label_w, bh, anchor="t",
                  paras=[_p([_run(ll[0], lpt_, txt_c, True)], "l", lpt_)]
                  + [_p([_run(b, bpt_, t["grey"])], "l", bpt_) for b in bl])
            if not (_known(r["low"]) and _known(r["high"])):
                _open_range(s, r, cy, bar_h, X, f, x0, bar_c, txt_c)
                y += pitch
                continue
            # bar and end labels
            bx0, bx1 = X(r["low"]), X(r["high"])
            if bx1 < bx0:
                raise ValueError(f"{r['label']}: low above high")
            shape(s, f"Bar: {r['label']}", bx0, cy - bar_h / 2, bx1 - bx0, bar_h, fill=bar_c)
            # alternative case: dashed outline box with its own label below
            if r.get("alt") and _known(r["alt"]["low"]) and _known(r["alt"]["high"]):
                a = r["alt"]
                ax0, ax1 = X(a["low"]), X(a["high"])
                shape(s, f"Alt: {r['label']}", ax0, cy - bar_h / 2, ax1 - ax0, bar_h,
                      line=_ln(mark_c, 1, "dash"))
                lab = f"{a['label']}: {f(a['low'])}–{f(a['high'])}"
                aw = text_w(lab, spt) + 0.02 * EMU_IN
                ax = min(max((ax0 + ax1) / 2 - aw / 2, x0 - pad), x1 + pad - aw)
                text(s, f"Alt label: {r['label']}", ax, cy + bar_h / 2 + 0.02 * EMU_IN, aw, small, [lab], spt,
                     mark_c if not ref else t["grey_dark"], algn="ctr", fill=t["white"] if knock else None)
                if knock:
                    foreground.append(s.parts.pop())
            vpt, gap = 8, 0.04 * EMU_IN
            for v, xx, al in ((r["low"], bx0 - gap, "r"), (r["high"], bx1 + gap, "l")):
                vw = text_w(f(v), vpt) + 0.02 * EMU_IN
                text(s, f"Value: {r['label']} {v}", xx - vw if al == "r" else xx, cy - vpt * LINE * PT / 2, vw,
                     vpt * LINE * PT, [f(v)], vpt, txt_c, algn=al, anchor="ctr", fill=t["white"])  # white ground over dashed alt edges
                if horizontal_bands or knock:
                    foreground.append(s.parts.pop())  # keep endpoint values above reference lines
            # markers: diamond on the bar, label above
            for m in [m for m in r.get("markers") or [] if _known(m["value"])]:
                d = min(0.16 * EMU_IN, bar_h * 0.8)
                shape(s, f"Marker: {r['label']} {m['label']}", X(m["value"]) - d / 2, cy - d / 2, d, d,
                      fill=t["white"] if not ref else t["grey_dark"], prst="diamond",
                      line=_ln(t["grey_dark"] if not ref else t["white"], 0.75))
                if _line_echo(m, sl.get("lines")):
                    continue
                lab = _label(m['label'], f(m['value']))
                mw = text_w(lab, spt) + 0.02 * EMU_IN
                text(s, f"Marker label: {r['label']} {m['label']}", X(m["value"]) - mw / 2,
                     cy - bar_h / 2 - small - 0.02 * EMU_IN, mw, small, [lab], spt, t["grey_dark"], algn="ctr",
                     fill=t["white"] if knock else None)
                if knock:
                    foreground.append(s.parts.pop())
            y += pitch

    # reference lines on top of the bars
    for (_, _, tier, _), ln in placed:
        color, lpt_, dash = _line_style(ln.get("emphasis"))
        line(s, f"Line: {ln['label']}", X(ln["value"]), rows_top - tier * tier_h - 0.04 * EMU_IN, X(ln["value"]),
             axis_y, color, lpt_, dash)
    s.parts.extend(foreground)
    for r, cy in callouts:
        _callout(s, r, cy, bar_h, X, x1 + pad)
    if strip:
        _strip(s, strip, X, f, axis_y + 0.04 * EMU_IN, strip_rh, k * step, lo, hi)


def _callout(s, r, cy, bar_h, X, right):
    """Spec v2 row `callout` (Morgan Stanley p9 margin sensitivity): a boxed note above the row at the chart's right
    edge, its pointer on the bar's top near the low end."""
    t, pt = THEME, 7.5
    w = 0.16 * W
    cpt, cl = fit(r["callout"], w - 0.1 * EMU_IN, 5 * pt * LINE * PT, pt, 6, bold=True)
    h = len(cl) * cpt * LINE * PT + 0.1 * EMU_IN
    bx, by = right - w, cy - bar_h / 2 - 0.2 * EMU_IN - h
    tx, ty = X(r["low"]) + 0.25 * (X(r["high"]) - X(r["low"])), cy - bar_h / 2
    av = (f'<a:gd name="adj1" fmla="val {round((tx - bx - w / 2) / w * 100000)}"/>'
          f'<a:gd name="adj2" fmla="val {round((ty - by - h / 2) / h * 100000)}"/>')
    shape(s, f"Callout: {r['label']}", bx, by, w, h, fill=t["white"], line=_ln(t["grey_dark"], 0.75),
          prst="wedgeRectCallout", anchor="ctr", av=av,
          paras=[_p([_run(ln, cpt, t["text"], True)], "ctr", cpt) for ln in cl])


def _strip(s, strip, X, f, y, rh, cell_w, lo, hi):
    """Spec v2: implied metrics at given share prices, one column under each axis value (Morgan Stanley p9).
    A header row of the values replaces the tick labels; rows below, hairline rules, tinted highlight rows."""
    t, pt = THEME, 7.5
    head_c = ((STYLE.get("table") or {}).get("header_color") or t["primary"]) if STYLE else t["primary"]
    vals = strip["values"]
    for r in strip["rows"]:
        if len(r["cells"]) != len(vals):
            raise ValueError(f"strip row {r['label']!r} has {len(r['cells'])} cells for {len(vals)} values")
    if not vals or any(not lo <= _num(v) <= hi for v in vals):
        raise ValueError("strip values must lie on the axis")
    rows = [(strip.get("header", ""), [f(v) for v in vals], "header")] + [
        (r["label"], r["cells"], r.get("style")) for r in strip["rows"]]
    if len(set(rows[0][1])) != len(vals):
        raise ValueError("strip prices must remain distinct at the printed axis precision")
    centers = [X(v) for v in vals]
    if any(a >= b for a, b in zip(centers, centers[1:])):
        raise ValueError("strip values must increase")
    # Price gaps can be much smaller than the axis step. Keep each header
    # and its whole column together, bounded by the adjacent midpoints.
    columns = []
    for j, x in enumerate(centers):
        left = max(x - cell_w / 2, (x + centers[j - 1]) / 2 if j else MX)
        right = min(x + cell_w / 2, (x + centers[j + 1]) / 2 if j + 1 < len(vals) else MX + CW)
        need = max(text_w(cells[j], pt, style in ("header", "highlight"))
                   for _, cells, style in rows) + .06 * EMU_IN
        centered = 2 * min(x - left, right - x)
        width = min(right - left, max(need, centered))
        start = min(max(left, x - width / 2), right - width)
        columns.append((start, width))
        if abs(start + width / 2 - x) > PT:
            line(s, f"Strip anchor {vals[j]}", x, y - .04 * EMU_IN, start + width / 2, y, t["grey"], .5)
    label_w = columns[0][0] - MX
    for i, (label, cells, style) in enumerate(rows):
        bold = style in ("header", "highlight")
        if style == "highlight":
            shape(s, f"Strip fill: {label}", MX, y, CW, rh, fill=t["tint"])
        lpt, ll = fit(label, label_w - 0.05 * EMU_IN, rh, pt, 6, bold=bold)
        text(s, f"Strip label: {label}", MX + 0.05 * EMU_IN, y, label_w, rh, ll, lpt, head_c if bold else t["text"],
             bold=bold, anchor="ctr")
        for v, c, (left, width) in zip(vals, cells, columns):
            try:
                cpt, cl = fit(c, width - 0.04 * EMU_IN, rh, pt, 6, bold=bold)
            except ValueError as exc:
                raise ValueError("strip values are too close for aligned columns") from exc
            text(s, f"Strip: {label} {v}" if style != "header" else f"Strip value {v}", left, y, width,
                 rh, cl, cpt, head_c if style == "header" else t["text"], bold=bold, algn="ctr", anchor="ctr")
        y += rh
        rule = (t["primary"], 1) if style == "header" else (t["grey_light"], 0.5)
        tb = (STYLE or {}).get("table") or {}
        if tb.get("header_rule" if style == "header" else "row_rule"):  # the house's own table rules (MS: dark hairlines)
            rule = tuple(tb["header_rule" if style == "header" else "row_rule"])
        line(s, f"Strip rule {i}", MX, y, MX + CW, y, *rule)


def _open_range(s, r, cy, bar_h, X, f, x0, color, txt_c):
    """A row with an n.a. endpoint: no bar (a zero would invent one); a tick at each known end, labelled, and
    "Low: n.a." / "High: n.a." where the missing end would be."""
    known = [X(r[k]) for k in ("low", "high") if _known(r[k])]
    vpt, gap, h = 8, 0.04 * EMU_IN, 8 * LINE * PT
    if not known:
        text(s, f"Value: {r['label']} n.a.", x0, cy - h / 2, text_w("n.a.", vpt) + 0.02 * EMU_IN, h, ["n.a."], vpt,
             txt_c, anchor="ctr")
        return
    for xx in known:
        line(s, f"Tick: {r['label']}", xx, cy - bar_h / 2, xx, cy + bar_h / 2, color, 2)
    for k, xx, al in (("low", min(known) - gap, "r"), ("high", max(known) + gap, "l")):
        lab = f(r[k]) if _known(r[k]) else f"{k.capitalize()}: n.a."
        vw = text_w(lab, vpt) + 0.02 * EMU_IN
        text(s, f"Value: {r['label']} {lab}", xx - vw if al == "r" else xx, cy - h / 2, vw, h, [lab], vpt, txt_c,
             algn=al, anchor="ctr")


# --- tables --------------------------------------------------------------------------------------------------

def _is_num(c):
    return bool(re.fullmatch(r"[\s$€£(+−–-]*[\d.,]+[\s%xX)bnmk]*", c or "")) or c in ("n.a.", "n.m.", "–", "")


IND = round(0.1 * EMU_IN)  # spec v2 ratio rows: label indent


def _ind():
    """Ratio-row label indent: profile table.indent (share of the slide width; wave 4 Z), else IND."""
    tb = (STYLE or {}).get("table") or {}
    return round(tb["indent"] * W) if tb.get("indent") is not None else IND


def _house_numbers(rows, nums):
    """Profile numbers (wave 4 Z, opt-in): `negative` "parens" writes -5.2% as (5.2%), "minus" the reverse;
    `dollar` "first_total" keeps a leading $ only on the first row and on subtotal / highlight rows."""
    neg, dol = nums.get("negative"), nums.get("dollar")
    out = []
    for i, r in enumerate(rows):
        keep = i == 0 or r.get("style") in ("subtotal", "highlight")
        cells = []
        for j, c in enumerate(r["cells"]):
            if j and c:
                if neg == "parens":
                    c = re.sub(r"^[-−–]\s*(\$?\s?[\d.,]+\s?[%x]?)$", r"(\1)", c)
                elif neg == "minus":
                    c = re.sub(r"^\((\$?\s?[\d.,]+\s?[%x]?)\)$", r"-\1", c)
                if dol == "first_total" and not keep:
                    c = re.sub(r"^(\(?)\$\s?(?=[\d(])", r"\1", c)
            cells.append(c)
        out.append(dict(r, cells=cells))
    return out


def _spaced(c):
    """Profile numbers.space (Goldman): "$ 5,722", "9.3 %", "6.8 x"."""
    c = re.sub(r"^(\(?)([$€£])(?=\d)", r"\1\2 ", c)
    return re.sub(r"(?<=\d)([%x])(?=\)?$)", r" \1", c)


def _natural(cols, rows, pt):
    """Width each column needs unwrapped: widest body cell, or the widest header word (headers may wrap)."""
    out = []
    for j, c in enumerate(cols):
        body = max((text_w(r["cells"][j], pt, r.get("style") == "subtotal") + (_ind() if j == 0 and r.get("_ratio") else 0)
                    for r in rows if r.get("style") != "section"), default=0)
        head = max((text_w(wd, pt, True) for wd in c.split()), default=0)
        if ((STYLE or {}).get("notes") or {}).get("marker_join"):  # opt-in (HOR-r3): a marker stays on its word
            head = max([head] + [text_w(a, pt, True) + 0.65 * text_w(" " + b, pt, True)
                                 for a, b in re.findall(r"(\S+) ((?:\(\d{1,2}\))+)(?!\S)", c)])
        out.append(max(body, head) + 2 * CELL_MX + COL_AIR)
    return out


def _head_room(cols, pt, nat, tw, limit):
    """Opt-in (HOR-r1): `nat` widened, from the spare `tw - sum(nat)`, just enough for each header that would wrap
    past `limit` lines at its natural width (0.02in steps), in column order while spare lasts."""
    nat, spare, step = list(nat), tw - sum(nat), 0.02 * EMU_IN
    for j, c in enumerate(cols):
        extra = 0
        while len(_wrap(c, pt, nat[j] + extra - 2 * CELL_MX, True) or [0] * 99) > limit and extra + step <= spare:
            extra += step
        if len(_wrap(c, pt, nat[j] + extra - 2 * CELL_MX, True) or [0] * 99) <= limit:
            nat[j] += extra
            spare -= extra
    return nat


def _join_mark(lines, pt, w):
    """Opt-in (HOR-r3) `notes.marker_join`: a wrapped header whose last line is only a footnote marker ("1H'29" /
    "(7)") gets it back on the line before, where `notes.superscript` raises it, if the raised marker (about 0.65 of
    the size) fits the width. Characters are unchanged."""
    if lines and len(lines) > 1 and re.fullmatch(r"(?:\(\d{1,2}\))+", lines[-1]):
        joined = f"{lines[-2]} {lines[-1]}"
        if text_w(lines[-2], pt, True) + 0.65 * text_w(" " + lines[-1], pt, True) <= w:
            return lines[:-2] + [joined]
    return lines


def _table_layout(cols, rows, w, h, my=None):
    """Font size, column widths, wrapped header and body cells, header and row heights; the first
    (label) column wraps to 3 lines when the numbers need the room."""
    ft = (STYLE or {}).get("fit") or {}
    for pt in [BODY_PT - k * 0.5 for k in range(int((BODY_PT - BODY_FLOOR) * 2) + 1)]:
        lh = pt * (_TIGHT or LINE) * PT
        nat = _natural(cols, rows, pt)
        if sum(nat) > w:
            rest = sum(nat[1:])
            if w - rest < 0.9 * EMU_IN:
                continue
            nat[0] = w - rest
        cap = ((STYLE or {}).get("table") or {}).get("max_stretch")  # a narrow table keeps near its natural width
        tw = min(w, cap * sum(nat)) if cap else w
        mw = ((STYLE or {}).get("table") or {}).get("max_width")  # wave 4 Z: the house's typical table width
        if mw:
            tw = min(tw, max(sum(nat), mw * CW))
        if ft.get("head_widths"):  # opt-in (HOR-r1): spare width first to headers that would wrap past the limit
            lim = ft.get("header_lines", 2)
            for k in range(lim, min(ft.get("head_target", lim), lim) - 1, -1):  # opt-in (HOR-r3): a line at a time
                nat = _head_room(cols, pt, nat, tw, k)
        widths = [n + (tw - sum(nat)) / len(nat) for n in nat]
        heads = [_wrap(c, pt, cw - 2 * CELL_MX, True) for c, cw in zip(cols, widths)]
        if ((STYLE or {}).get("notes") or {}).get("marker_join"):
            heads = [_join_mark(hh, pt, cw - 2 * CELL_MX) for hh, cw in zip(heads, widths)]
        body = [[_wrap(c, pt, (tw if sec else cw) - 2 * CELL_MX - (_ind() if j == 0 and r.get("_ratio") else 0),
                       sec or r.get("style") in ("subtotal", "highlight")) for j, (c, cw) in enumerate(zip(r["cells"], widths))]
                for r in rows for sec in [r.get("style") == "section"]]
        if None in heads or any(None in r for r in body):
            continue  # a word wider than its column (bold highlight cells are measured regular in _natural)
        lines = [max(len(c) for c in r) for r in body]
        if max(len(hh) for hh in heads) > ((STYLE or {}).get("fit") or {}).get("header_lines", 2) or (lines and max(lines) > _CELL_LINES):
            continue
        head_h = max(len(hh) for hh in heads) * lh + 2 * CELL_MY + 0.04 * EMU_IN * _AIR
        pad = 2 * CELL_MY + 0.03 * EMU_IN if my is None else 2 * my + 0.01 * EMU_IN
        if STYLE:  # house row pitch: one-line row = row_pitch x type size
            pad = max(STYLE["body"]["row_pitch"] * pt * PT - lh, 0 if _TIGHT else 0.01 * EMU_IN)
        need = head_h + sum(n * lh + pad for n in lines)
        if need > h:
            continue
        spare = min((h - need) / max(len(rows), 1), 0.3 * EMU_IN - (lh + pad), 0.06 * EMU_IN)  # air, capped
        if STYLE:  # air: the house's own spare per row; justify: what it may stretch to fill a page (em caps)
            spare = min(spare, STYLE["body"].get("air", 0) * pt * PT)
            spare = max(spare, min((h - need) / max(len(rows), 1), STYLE["body"].get("justify", 0) * pt * PT))
        return pt, widths, heads, body, head_h, [n * lh + pad + max(spare, 0) for n in lines]
    return None


def _table_panel(s, p, x, y, w, h, v2=False):
    t = THEME
    cols = p["columns"]
    align = p.get("align") or ["left"] + ["right"] * (len(cols) - 1)
    rows = p["rows"]
    nums = (STYLE or {}).get("numbers") or {}
    if v2:  # ratio rows (% Growth, % Margin): italic, label indented; an explicit style wins
        rows = [dict(r, _ratio=r.get("style") == "ratio" or (not r.get("style") and r["cells"][0].lstrip().startswith("%")))
                for r in rows]
    if nums.get("negative") or nums.get("dollar"):
        rows = _house_numbers(rows, nums)
    if nums.get("space"):
        rows = [dict(r, cells=[_spaced(c) if j and _is_num(c) else c for j, c in enumerate(r["cells"])]) for r in rows]
    spanners = (p.get("spanners") or []) if v2 else []
    span_h = (BODY_PT * LINE * PT + 0.08 * EMU_IN * _AIR) if spanners else 0
    note_h = (BODY_PT * LINE * PT + 0.1 * EMU_IN * _AIR) if v2 and p.get("mark_note") else 0
    lay = _table_layout(cols, rows, w, h - span_h - note_h)
    my = None
    if lay is None and v2:  # dense: bank row pitch is ~1.25x the type size; ours with default padding ~1.9x
        my = DENSE_MY
        lay = _table_layout(cols, rows, w, h - span_h - note_h, my)
    if lay is None:
        raise ValueError(f"table {p.get('title')!r} does not fit its panel ({len(rows)} rows, {len(cols)} columns)")
    pt, widths, heads, body, head_h, row_hs = lay
    _USED.append(pt)
    tb = (STYLE or {}).get("table") or {}
    right = x + w
    if tb.get("align") == "center":
        x += (w - sum(widths)) / 2
    sst = tb.get("spanner") or {}  # profile: label colour and weight, rule colour, weight and dash (Citi dotted)
    s_c, s_b = sst.get("color", t["primary"]), sst.get("bold", True)
    for sp in spanners:  # spec v2: a bold label over a group of columns with a rule under it (Premium Paid, ...)
        left = x + sum(widths[:sp["from"]])
        sw = sum(widths[sp["from"]:sp["to"] + 1])
        lh = pt * LINE * PT
        spt, _ = fit(sp["label"], sw - 2 * CELL_MX, lh, pt, 5, bold=s_b)  # one line: a wrap would cross its rule
        text(s, f"Spanner: {sp['label']}", left, y, sw, lh, [sp["label"]], spt, s_c, bold=s_b, algn="ctr")
        line(s, f"Spanner rule: {sp['label']}", left + CELL_MX, y + lh + 0.03 * EMU_IN, left + sw - CELL_MX,
             y + lh + 0.03 * EMU_IN, sst.get("rule_color", s_c), sst.get("rule_pt", 0.75), sst.get("dash"))
    y += span_h
    al = lambda a: {"left": "l", "right": "r", "center": "ctr"}[a]
    dark = tuple(tb.get("header_rule") or (t["primary"], 1))
    head_rule = (None, 0) if "header_rule" in tb and tb["header_rule"] is None else dark  # null: no rule (wave 4 Z)
    corner, hb = tb.get("corner") or {}, tb.get("header_bold", True)  # corner: the "$ in millions" cell (Goldman)
    hrun = lambda ln, j: (_run(ln, pt, corner.get("color") or tb.get("header_color") or t["primary"], hb,
                               corner.get("italic", False), corner.get("underline", False)) if j == 0 and corner
                          else _run(ln, pt, tb.get("header_color") or t["primary"], hb))
    trs = [{"h": head_h, "cells": [
        {"paras": [_p([hrun(ln, j)], al(align[j]), pt, line=_TIGHT) for ln in heads[j]],
         "bottom": head_rule, **({"fill": tb["header_fill"]} if tb.get("header_fill") else {})} for j in range(len(cols))]}]
    rule = lambda k, d: tuple(tb[k]) if tb.get(k) else (None, 0) if k in tb else d  # null in a profile: no rule
    row_rule, last_rule = rule("row_rule", (t["grey_light"], 0.5)), rule("last_rule", (t["grey"], 0.75))
    hil_rule = rule("highlight_rule", None)
    hang = {j for j in range(1, len(cols)) if nums.get("hang_parens")
            and any(_is_num(r["cells"][j]) and r["cells"][j].rstrip().endswith(")") for r in rows)}
    paren = 333 / 1000 * pt * PT                  # Arial ")" advance: positives hang so digits align
    for i, (r, cells, rh) in enumerate(zip(rows, body, row_hs)):
        if STYLE:
            # Wrapped lines already occupy row height, even when every label wraps.
            my = round(max(rh - max(map(len, cells)) * pt * (_TIGHT or LINE) * PT, 0) / 2)
        sub, hil, sec = r.get("style") == "subtotal", r.get("style") == "highlight", r.get("style") == "section"
        last, ital = i == len(rows) - 1, r.get("_ratio", False) and tb.get("ratio_italic", True)
        kb = (sub and tb.get("subtotal_bold", True)) or hil or sec   # wave 4 Z: some houses set totals regular
        band = tb.get("band_fill") if i % 2 and not (sub or hil) else None
        color = (tb.get("key_color") or t["text"]) if sub or hil else t["text"]
        mr = lambda j, c: paren if j in hang and _is_num(c) and c.strip() and not c.rstrip().endswith(")") else 0
        trs.append({"h": rh, **({"my": my} if my is not None else {}), "cells": [
            {**({"span": len(cols)} if sec and not j else {"merged": True} if sec else {}),
             "paras": [_p([_run(ln, pt, color, kb, ital)], al(align[j]) if not (j and _is_num(c))
                          else "r", pt, _ind() if r.get("_ratio") and not j else 0, mr(j, c), line=_TIGHT) for ln in cells[j]],
             "fill": (tb["key_fill"] if "key_fill" in tb else t["tint"]) if hil else tb.get("subtotal_fill") if sub else band,
             "top": (dark if sub and not (i and rows[i - 1].get("style") == "subtotal")
                     else hil_rule if hil else None),
             "bottom": last_rule if last else hil_rule if hil and hil_rule and hil_rule[0] else row_rule}
            for j, c in enumerate(r["cells"])]})
    table(s, f"Table: {p.get('title', '')}", x, y, widths, trs)
    bottom = y + head_h + sum(row_hs)
    if v2 and (p.get("marks") or p.get("mark_note")):
        return _marks(s, p, x, y + head_h, widths, row_hs, rows, align, pt, bottom, right)
    return bottom


def _marks(s, p, x, y, widths, row_hs, rows, align, pt, bottom, right):
    """Spec v2 cross-references (Morgan Stanley p18-19): a red ellipse round each marked cell ([row, column]) and,
    under the table, a sample ellipse with `mark_note` ("High / Low shown on p. 9"); returns the panel's bottom."""
    red = "C00000"
    for ri, cj in p.get("marks") or []:
        if not (0 <= ri < len(rows) and 0 <= cj < len(widths)):
            raise ValueError(f"mark {[ri, cj]} is outside table {p.get('title')!r}")
        c = rows[ri]["cells"][cj]
        tw, cx0 = text_w(c, pt), x + sum(widths[:cj])
        a = "right" if cj and _is_num(c) else align[cj]
        mid = {"right": cx0 + widths[cj] - CELL_MX - tw / 2, "left": cx0 + CELL_MX + tw / 2}.get(a, cx0 + widths[cj] / 2)
        ry, rh = y + sum(row_hs[:ri]), row_hs[ri]
        ew, eh = tw + 0.2 * EMU_IN, min(rh * 1.25, 1.9 * pt * LINE * PT)
        shape(s, f"Mark {ri},{cj}", mid - ew / 2, ry + rh / 2 - eh / 2, ew, eh, prst="ellipse", line=_ln(red, 1))
    if p.get("mark_note"):
        lh = pt * LINE * PT
        nw = text_w(p["mark_note"], pt) + 0.04 * EMU_IN
        ny = bottom + 0.06 * EMU_IN
        text(s, "Mark note", right - nw, ny, nw, lh, [p["mark_note"]], pt, algn="r")
        shape(s, "Mark sample", right - nw - 0.45 * EMU_IN, ny, 0.35 * EMU_IN, lh, prst="ellipse", line=_ln(red, 1))
        bottom = ny + lh
    return bottom


def _labelled_panel(s, p, x, y, w, h):
    t = THEME
    rows = p["rows"]
    for pt in [BODY_PT - k * 0.5 for k in range(int((BODY_PT - BODY_FLOOR) * 2) + 1)]:
        lh = pt * LINE * PT
        lw = min(0.4 * w, max(text_w(r["cells"][0], pt, True) for r in rows) + 2 * CELL_MX + 0.1 * EMU_IN * _AIR)
        tw = w - lw
        wrapped = [(_wrap(r["cells"][0], pt, lw - 2 * CELL_MX, True), _wrap(r["cells"][1], pt, tw - 2 * CELL_MX))
                   for r in rows]
        if not all(a and b for a, b in wrapped):
            continue
        hs = [max(len(a), len(b)) * lh + 2 * CELL_MY + 0.12 * EMU_IN * _AIR for a, b in wrapped]
        if sum(hs) <= h:
            break
    else:
        raise ValueError(f"labelled panel {p.get('title')!r} does not fit")
    _USED.append(pt)
    trs = [{"h": rh, "cells": [
        {"paras": [_p([_run(ln, pt, t["white"], True)], "l", pt) for ln in a], "fill": t["primary"],
         "bottom": (t["white"], 1.5)},
        {"paras": [_p([_run(ln, pt, t["text"])], "l", pt) for ln in b], "bottom": (t["grey_light"], 0.5)}]}
        for (a, b), rh in zip(wrapped, hs)]
    table(s, f"Labelled: {p.get('title', '')}", x, y, [lw, tw], trs)


def _panel_title(s, p, x, y, w):
    if not p.get("title"):
        return y
    size, color, bold, pst = 10, THEME["accent"], True, {}
    if STYLE and STYLE.get("panel_title"):
        pst = STYLE["panel_title"]
        size, color, bold = round(pst["size"] * s.h / PT * 2) / 2, pst["color"], pst.get("bold", True)
    title, units = p["title"], None
    m = re.fullmatch(r"(.*?)\s*\((.*[A-Za-z]{2}.*)\)\s*", title) if pst.get("sub") else None
    if m and m.group(1):  # Morgan Stanley: the units in brackets become a regular second line
        title, units = m.groups()
    algn = "ctr" if pst.get("align") == "center" else "l"
    tpt, tl = fit(title, w, 2 * size * LINE * PT, size, size - 2, bold=bold)
    th = len(tl) * tpt * LINE * PT
    text(s, f"Panel title: {title}", x, y, w, th, tl, tpt, color, bold=bold, algn=algn)
    if units:
        sub = pst["sub"]
        spt = round(sub["size"] * s.h / PT * 2) / 2
        upt, ul = fit(units, w, 2 * spt * LINE * PT, spt, spt - 1.5, bold=sub.get("bold", False))
        uh = len(ul) * upt * LINE * PT
        text(s, f"Panel units: {title}", x, y + th, w, uh, ul, upt, sub.get("color", THEME["text"]),
             bold=sub.get("bold", False), algn=algn)
        th += uh
    if pst.get("rule"):  # Goldman: a rule under the panel title, across the panel
        line(s, f"Panel rule: {title}", x, y + th + 0.03 * EMU_IN, x + w, y + th + 0.03 * EMU_IN, *pst["rule"])
        th += 0.06 * EMU_IN
    return y + th + 0.08 * EMU_IN * _AIR


def _grid_panel(s, p, x, y, w, h):
    """Spec v2 sensitivity grid (Goldman Sachs p5, Citi p14): a filled spanner naming the column variable over the
    value columns, a rotated band naming the row variable, bold row and column values, the base case tinted and bold
    (`base`: [row, column], default the centre)."""
    t = THEME
    cols, rows = p["columns"], p["rows"]
    if ((STYLE or {}).get("numbers") or {}).get("space"):
        rows = [dict(r, cells=[_spaced(c) for c in r["cells"]]) for r in rows]
    base = p.get("base") or [len(rows) // 2, len(cols) // 2]
    grid = (STYLE or {}).get("grid") or {}
    base_fill = grid.get("base_fill", t["tint"])
    base_bold = grid.get("base_bold", True)
    default = {"fill": t["primary"], "text": t["white"]}
    header = grid.get("header") or default
    band = grid.get("band") or default
    band_w = 0.22 * EMU_IN
    tx, tw = x + band_w + 0.04 * EMU_IN, w - band_w - 0.04 * EMU_IN
    for pt in [BODY_PT - k * 0.5 for k in range(int((BODY_PT - BODY_FLOOR) * 2) + 1)]:
        lh = pt * LINE * PT
        rh = lh + 2 * CELL_MY + 0.06 * EMU_IN * _AIR
        least = max(STYLE["body"]["row_pitch"] * pt * PT, lh + 0.02 * EMU_IN * _AIR) if STYLE else rh  # house pitch when tight
        lw = max(text_w(r["label"], pt, True) for r in rows) + 2 * CELL_MX + COL_AIR
        cw = max(text_w(c, pt, True) for r in rows for c in r["cells"] + cols) + 2 * CELL_MX + COL_AIR
        if lw + cw * len(cols) <= tw and (len(rows) + 2) * least <= h:
            break
    else:
        raise ValueError(f"grid {p.get('title')!r} does not fit its panel")
    _USED.append(pt)
    stretch = STYLE["body"].get("justify", 0) * pt * PT if STYLE else 0
    rh = min(rh + 0.04 * EMU_IN + stretch, h / (len(rows) + 2))  # a little air when there is room
    cw = min((tw - lw) / len(cols), 1.6 * cw)                      # compact: banks never stretch a 3x3 grid
    if (((STYLE or {}).get("table") or {}).get("align")) == "center":  # Goldman centres a grid in its slot
        off = (tw - lw - cw * len(cols)) / 2
        x, tx = x + off, tx + off
    tw = lw + cw * len(cols)
    shape(s, f"Grid header: {p.get('col_header', '')}", tx + lw, y, cw * len(cols), rh, fill=header["fill"],
          anchor="ctr", paras=[_p([_run(p.get("col_header", ""), pt, header["text"], True)], "ctr", pt)])
    y += rh
    bpt, bl = fit(p.get("row_header", ""), len(rows) * rh - 0.04 * EMU_IN, band_w, pt, 6, bold=True)
    shape(s, f"Grid band: {p.get('row_header', '')}", x, y + rh, band_w, len(rows) * rh, fill=band["fill"],
          anchor="ctr", vert="vert270", paras=[_p([_run(ln, bpt, band["text"], True)], "ctr", bpt) for ln in bl])
    cell = lambda v, bold, algn, **kw: {"paras": [_p([_run(v, pt, t["primary"] if bold else t["text"], bold)], algn, pt)],
                                        **kw}
    trs = [{"h": rh, "cells": [cell("", False, "r")] + [cell(c, True, "ctr", bottom=(t["primary"], 1)) for c in cols]}]
    for i, r in enumerate(rows):
        last = (t["grey"], 0.75) if i == len(rows) - 1 else (t["grey_light"], 0.5)
        trs.append({"h": rh, "cells": [cell(r["label"], True, "r", bottom=last)] + [
            cell(c, [i, j] == list(base) and base_bold, "ctr", bottom=last, fill=base_fill if [i, j] == list(base) else None)
            for j, c in enumerate(r["cells"])]})
    table(s, f"Grid: {p.get('title', '')}", tx, y, [lw] + [cw] * len(cols), trs)


def _bullets_panel(s, p, x, y, w, h):
    """Spec v2 commentary column (Morgan Stanley p19): one bullet per row, wrapped, top-aligned."""
    t, ind = THEME, 0.14 * EMU_IN
    lv = [min(max(r.get("level", 1), 1), 2) for r in p["rows"]]  # level 2: an en-dash sub-point (Morgan Stanley)
    for pt in [BODY_PT - k * 0.5 for k in range(int((BODY_PT - BODY_FLOOR) * 2) + 1)]:
        lh = pt * LINE * PT
        wrapped = [_wrap(r["cells"][0], pt, w - ind * n) for r, n in zip(p["rows"], lv)]
        if all(wrapped) and sum(len(b) * lh + 0.08 * EMU_IN * _AIR for b in wrapped) <= h:
            break
    else:
        raise ValueError(f"bullets {p.get('title')!r} do not fit")
    _USED.append(pt)
    if p.get("divider"):  # a rule between the rationale column and the exhibit beside it
        line(s, "Divider", x + w + 0.15 * EMU_IN, y, x + w + 0.15 * EMU_IN, y + h, t["grey_light"], 0.75)
    for i, (b, n) in enumerate(zip(wrapped, lv)):
        text(s, f"Bullet mark {i}", x + ind * (n - 1), y, ind, lh, ["\u2022" if n == 1 else "\u2013"], pt, t["primary"])
        text(s, f"Bullet {i}", x + ind * n, y, w - ind * n, len(b) * lh, b, pt)
        y += len(b) * lh + 0.08 * EMU_IN * _AIR


def _draw_panel(s, p, x, y, w, h, v2=False):
    if p["kind"] == "table":
        _table_panel(s, p, x, y, w, h, v2)
    elif p["kind"] == "labelled":
        _labelled_panel(s, p, x, y, w, h)
    elif v2 and p["kind"] == "grid":
        _grid_panel(s, p, x, y, w, h)
    elif v2 and p["kind"] == "bullets":
        _bullets_panel(s, p, x, y, w, h)
    elif v2 and p["kind"] in ("bridge", "line", "columns", "ring", "timeline", "cards", "combo", "hbars", "scatter"):  # spec v2: render_charts.py
        from . import render_charts
        render_charts.draw(s, p, x, y, w, h)
    else:
        raise ValueError(f"unknown panel kind {p['kind']!r}")


def _continued(panels):
    """Opt-in (fit.calib.continue): a table alone in its row, under a table alone in its row with the same columns,
    continues it: its rows join the table above under one header, its own title (if it says something new) as a
    bold section row across the table. Real pages print one header over such blocks; a spec splits them at the
    18-row cap or at each section."""
    rows, out = {}, []
    for p in panels:
        rows.setdefault(p.get("row", 1), []).append(p)
    alone = lambda p: p["kind"] == "table" and "row" in p and len(rows[p["row"]]) == 1
    for p in panels:
        up = out[-1] if out else None
        if up and alone(p) and alone(up) and p["columns"] == up["columns"] and p.get("align") == up.get("align"):
            title = re.sub(r"\s*\(continued\)\s*$", "", p.get("title") or "", flags=re.I)
            head = [] if title in ("", up.get("title"), up.get("_first"), p["columns"][0]) else [
                {"cells": [title] + [""] * (len(p["columns"]) - 1), "style": "section"}]
            n = len(up["rows"]) + len(head)
            out[-1] = dict(up, rows=up["rows"] + head + p["rows"], _first=up.get("_first", up.get("title")),
                           marks=(up.get("marks") or []) + [[i + n, j] for i, j in p.get("marks") or []],
                           row=up["row"])
            rows[up["row"]] = [out[-1]]
        else:
            out.append(p)
    return out


def _need(p, pt=BODY_PT):
    """Width a panel would like, for sharing a row (v2 kinds included)."""
    if p["kind"] == "table":
        return sum(_natural(p["columns"], p["rows"], pt))
    if p["kind"] == "grid":
        return 0.3 * EMU_IN + sum(_natural([""] + p["columns"], [{"cells": [r["label"]] + r["cells"]} for r in p["rows"]], pt))
    if p["kind"] == "bullets":
        return 0.28 * CW
    return 0.35 * CW


def _panel_rows(s, panels, top, bottom):
    """Spec v2 panel rows (_panel_rows_at). With a profile `fit` (opt-in) the page is laid out at the largest single
    body size at which every row fits, tried from the house size down: a low floor must not let one row claim its
    height at the smallest type and squeeze the others."""
    if not (STYLE or {}).get("fit") or BODY_PT == BODY_FLOOR:
        return _panel_rows_at(s, panels, top, bottom)
    err = None
    sizes = [BODY_PT - k * 0.5 for k in range(int((BODY_PT - BODY_FLOOR) * 2) + 1)]
    tabs = [p for p in panels if p["kind"] == "table"]
    if _MIXED and tabs and len({p.get("row", 1) for p in panels}) > 1:
        # opt-in (fit.calib.mixed): the row of the largest table keeps the largest type the page allows; the other
        # rows share one size no larger, down to _MIXED of it (banks set sensitivity grids under the projections)
        main = max(tabs, key=lambda p: len(p["rows"]) * len(p["columns"])).get("row", 1)
        for pt in sizes:
            for rest in [r for r in sizes if pt * _MIXED <= r <= pt]:
                t = s.trial()
                try:
                    _panel_rows_at(t, panels, top, bottom, caps=(main, pt, rest))
                except ValueError as e:
                    err = e
                    continue
                return s.absorb(t)
        raise err
    for pt in sizes:
        t = s.trial()
        try:
            with _type_cap(pt, exact=True):
                _panel_rows_at(t, panels, top, bottom)
        except ValueError as e:
            err = e
            continue
        return s.absorb(t)
    raise err


def _panel_rows_at(s, panels, top, bottom, caps=None):
    """Spec v2: panels with the same `row` sit side by side (widths by content); rows stack top-down. Each row gets
    the least height it can be drawn in (found on a scratch slide), plus a share of what is left in proportion to
    that minimum."""
    gap, vgap = 0.3 * EMU_IN * _AIR, 0.18 * EMU_IN * _AIR
    groups = {}
    for p in panels:
        groups.setdefault(p.get("row", 1), []).append(p)
    groups = [groups[k] for k in sorted(groups)]
    total = bottom - top - vgap * (len(groups) - 1)

    def draw(t, g, y, rh):
        need = [p["width"] for p in g] if all("width" in p for p in g) else [_need(p) for p in g]
        avail = CW - gap * (len(g) - 1)
        x = MX
        cap = _type_cap(caps[1] if g[0].get("row", 1) == caps[0] else caps[2], exact=True) if caps else contextlib.nullcontext()
        with cap:
            for p, n in zip(g, need):
                w = avail * n / sum(need)
                body_y = _panel_title(t, p, x, y, w)
                _draw_panel(t, p, x, body_y, w, y + rh - body_y, True)
                x += w + gap

    def fits(g, rh):
        try:
            draw(s.trial(), g, top, rh)
            return True
        except ValueError:
            return False

    least = []
    for g in groups:
        lo, hi = 0.0, total
        if not fits(g, hi):
            raise ValueError(f"panel row {[p.get('title') for p in g]} does not fit")
        for _ in range(18):
            mid = (lo + hi) / 2
            lo, hi = (lo, mid) if fits(g, mid) else (mid, hi)
        least.append(hi)
    spare = total - sum(least)
    if spare < 0:
        raise ValueError("panel rows do not fit the slide")
    plan, y = [], top
    for g, m in zip(groups, least):
        plan.append((g, y, m + spare * m / sum(least)))
        y += plan[-1][2] + vgap
    # one body size for the page: every panel starts at the smallest size any panel needs (a 2x2 never mixes sizes)
    # shortcut: render_charts panels do not report their size; they are capped, not matched, if they shrink further
    _USED.clear()
    t = s.trial()
    for g, yy, rh in plan:
        draw(t, g, yy, rh)
    if _USED and min(_USED) < BODY_PT and not caps:
        try:
            with _type_cap(min(_USED)):
                t2 = s.trial()
                for g, yy, rh in plan:
                    draw(t2, g, yy, rh)
            t = t2
        except ValueError:
            pass
    s.absorb(t)


def _stack(s, panels, x, w, top, bottom, v2=False):
    vgap = 0.2 * EMU_IN
    weights = [len(p["rows"]) + 2 if "rows" in p else 8 for p in panels]  # a chart panel has no rows: a mid-size table
    total = bottom - top - vgap * (len(panels) - 1)
    y = top
    for p, wt in zip(panels, weights):
        h = total * wt / sum(weights)
        body_y = _panel_title(s, p, x, y, w)
        _draw_panel(s, p, x, body_y, w, y + h - body_y, v2)
        y += h + vgap


def _column(s, panels, top, bottom, gap):
    """The longest panel in one column at full height, the others stacked beside it in spec order (the
    Morgan Stanley precedent page: 16 deals in a tall column, smaller tables in the other)."""
    main = max(range(len(panels)), key=lambda i: len(panels[i].get("rows", ())))
    rest = [p for i, p in enumerate(panels) if i != main]
    natural = lambda p, pt: sum(_natural(p["columns"], p["rows"], pt)) if p["kind"] == "table" else 0.35 * CW
    side_w = min(max(natural(p, BODY_PT) for p in rest), CW - gap - natural(panels[main], BODY_FLOOR))
    main_w = CW - gap - side_w
    main_x, side_x = (MX, MX + main_w + gap) if main == 0 else (MX + side_w + gap, MX)
    body_y = _panel_title(s, panels[main], main_x, top, main_w)
    _draw_panel(s, panels[main], main_x, body_y, main_w, bottom - body_y)
    _stack(s, rest, side_x, side_w, top, bottom)


def _tables(s, sl, top, bottom, column_fallback=False, v2=False):
    """Panels side by side, widths by content; if they do not fit, stacked, heights by row count.
    column_fallback tries one tall panel beside a stack of the others before stacking all.
    v2: panels that name a `row` are laid out in rows instead (_panel_rows)."""
    panels = sl["panels"]
    if v2 and any("row" in p for p in panels):
        if not 1 <= len(panels) <= _PANELS:
            raise ValueError(f"a spec v2 tables slide has 1 to {_PANELS} panels")
        return _panel_rows(s, panels, top, bottom)
    if not 1 <= len(panels) <= 3:
        raise ValueError("a tables slide has 1 to 3 panels")
    gap = 0.35 * EMU_IN
    need = [sum(_natural(p["columns"], p["rows"], BODY_PT)) if p["kind"] == "table" else 0.35 * CW for p in panels]
    if v2:
        need = [_need(p) for p in panels]
    avail = CW - gap * (len(panels) - 1)
    widths = [avail * n / sum(need) for n in need]
    try:
        trial = s.trial()
        x = MX
        for p, w in zip(panels, widths):
            body_y = _panel_title(trial, p, x, top, w)
            _draw_panel(trial, p, x, body_y, w, bottom - body_y, v2)
            x += w + gap
        s.absorb(trial)
        return
    except ValueError:
        if len(panels) == 1:
            raise
    if column_fallback:
        try:
            trial = s.trial()
            _column(trial, panels, top, bottom, gap)
            s.absorb(trial)
            return
        except ValueError:
            pass
    _stack(s, panels, MX, CW, top, bottom, v2)


# --- package -------------------------------------------------------------------------------------------------

_USED = []  # body sizes the panels drawn since the last clear settled on (spec v2 panel rows share the smallest)


@contextlib.contextmanager
def _type_cap(pt, exact=False):
    """Body type no larger than `pt` while drawing (panels that share a page with a football field); `exact`: only
    `pt` (panels that share one size)."""
    global BODY_PT, BODY_FLOOR, CELL_MX
    saved = BODY_PT, BODY_FLOOR, CELL_MX
    if pt < BODY_PT and ((STYLE or {}).get("fit") or {}).get("pad_scale"):
        CELL_MX = round(CELL_MX * pt / BODY_PT)  # opt-in (HOR-r2): cell padding shrinks with the type it pads
    BODY_PT, BODY_FLOOR = min(BODY_PT, pt), pt if exact else min(BODY_FLOOR, pt)
    try:
        yield
    finally:
        BODY_PT, BODY_FLOOR, CELL_MX = saved


@contextlib.contextmanager
def _area(mx, cw):
    """Draw into the column [mx, mx + cw] (spec v2 side columns); restores the house margins after."""
    global MX, CW
    saved = MX, CW
    MX, CW = round(mx), round(cw)
    try:
        yield
    finally:
        MX, CW = saved


def _least(s, draw, total):
    """Least height in which draw(slide, top, bottom) succeeds, found on scratch slides; None if not even `total`."""
    def ok(hh):
        try:
            draw(s.trial(), 0, hh)
            return True
        except ValueError:
            return False
    if not ok(total):
        return None
    lo, hi = 0.0, total
    for _ in range(18):
        mid = (lo + hi) / 2
        lo, hi = (lo, mid) if ok(mid) else (mid, hi)
    return hi


def _side_from(s, sl, side, top, bottom):
    """Spec v2 `side` with `from` (Citi p14): panel rows before row `from` run the full width; the side column sits
    beside the rows from there down, with an optional dashed `divider`. Heights: each block its least, plus a share
    of the spare in proportion."""
    vgap, gap = 0.18 * EMU_IN * _AIR, 0.3 * EMU_IN * _AIR
    upper = [p for p in sl["panels"] if p.get("row", 1) < side["from"]]
    lower = [p for p in sl["panels"] if p.get("row", 1) >= side["from"]]
    sw = round(CW * side["width"])
    left = side.get("at", "right") == "left"

    def up(t, y0, y1):
        _panel_rows(t, upper, y0, y1)

    def down(t, y0, y1):
        with _area(MX if left else MX + CW - sw, sw):
            _panel_rows(t, side["panels"], y0, y1)
        if lower:
            with _area(MX + sw + gap if left else MX, CW - sw - gap):
                _panel_rows(t, lower, y0, y1)

    total = bottom - top - vgap
    least = [_least(s, up, total) if upper else 0.0, _least(s, down, total)]
    if None in least or sum(least) > total:
        raise ValueError("panel rows and side column do not fit the slide")
    cut = top + (least[0] + (total - sum(least)) * least[0] / sum(least) if upper else -vgap)
    if upper:
        up(s, top, cut)
    down(s, cut + vgap, bottom)
    if side.get("divider"):  # Citi: a dashed rule between the grids and the bridge
        dx = MX + sw + gap / 2 if left else MX + CW - sw - gap / 2
        line(s, "Side divider", dx, cut + vgap, dx, bottom, THEME["grey_dark"], 0.75, "dash")


def _slide_xml(sl, deck, page, h, horizontal_bands=False, column_fallback=False, v2=False):
    s = _Slide(h)
    s.deck, s.v2 = deck, v2
    if _CONT and v2 and sl.get("layout") == "tables" and sl.get("panels"):
        sl = dict(sl, panels=_continued(sl["panels"]))
    if _CONT and v2 and (sl.get("side") or {}).get("panels") and not any("row" in p for p in sl["side"]["panels"]):
        # a side column's panels stack (no spec row: they would share one row of a quarter-width column)
        sl = dict(sl, side=dict(sl["side"], panels=[dict(p, row=i) for i, p in enumerate(sl["side"]["panels"], 1)]))
    if _echoes() and v2 and sl.get("panels"):
        sl = _unecho(sl)
    top = _header(s, sl)
    bottom = _notes(s, sl) - (0 if STYLE and STYLE["body"].get("justify") else 0.12 * EMU_IN * _AIR)  # justify: fill to the notes
    side, below = (sl.get("side"), sl.get("below")) if v2 else (None, None)
    frame = sl.get("frame") if v2 else None
    if frame:  # opt-in (wave 4 P): the body is drawn in boxes measured on a real page, not from the heading down
        bx, by, bw, bh = frame["body"]
        top, bottom = max(by * s.h, top), (by + bh) * s.h   # never above the heading as drawn
        if frame.get("boxes") and sl["layout"] == "tables" and not side:
            _framed(s, sl["panels"], frame["boxes"], top)
            _footer(s, deck, page)
            return slide_xml(s)
        with _area(bx * W, bw * W):
            return _slide_body(s, sl, deck, page, top, bottom, side, below, horizontal_bands, column_fallback, v2)
    return _slide_body(s, sl, deck, page, top, bottom, side, below, horizontal_bands, column_fallback, v2)


def _framed(s, panels, boxes, top=0):
    """Spec v2 `frame.boxes` [{"x", "y", "w", "h" (page fractions), "panels": [indices]}]: each box's panels are
    arranged inside that box as panel rows; the page shares the smallest body size any box needed. A box that
    cannot hold its panels raises ValueError (the caller splits the content; nothing is shrunk below the floor)."""
    if sorted(i for b in boxes for i in b["panels"]) != list(range(len(panels))):
        raise ValueError("frame boxes must hold every panel exactly once")

    def draw(t):
        used = []
        for b in boxes:
            if not b["panels"]:
                continue
            with _area(b["x"] * W, b["w"] * W):
                _panel_rows(t, [dict(panels[i]) for i in b["panels"]], max(b["y"] * t.h, top), (b["y"] + b["h"]) * t.h)
            used += _USED
        return used

    t = s.trial()
    used = draw(t)
    if used and min(used) < BODY_PT and max(used) > min(used):
        try:
            with _type_cap(min(used)):
                t2 = s.trial()
                draw(t2)
            t = t2
        except ValueError:
            pass
    s.absorb(t)


def _slide_body(s, sl, deck, page, top, bottom, side, below, horizontal_bands, column_fallback, v2):
    chart_type = _type_cap(8) if sl["layout"] == "football_field" else contextlib.nullcontext()
    if below and sl["layout"] == "football_field":  # v2: panels in a band under the chart
        cut = top + (bottom - top) * below["height"]
        with _type_cap(8):  # tables beside a chart share its 8 pt value type, not the house body size
            _panel_rows(s, below["panels"], cut + 0.18 * EMU_IN * _AIR, bottom)
        bottom = cut
    if side and side.get("from") and sl["layout"] == "tables":  # v2: rows above `from` full width, the side beside the rest
        _side_from(s, sl, side, top, bottom)
        side = None
        sl = dict(sl, panels=[])
    if side:  # v2: a column of panels beside the whole body (football fields: right only; their label column is fixed)
        gap = 0.3 * EMU_IN * _AIR
        sw = round(CW * side["width"])
        left = side.get("at", "right") == "left"
        if left and sl["layout"] == "football_field":
            raise ValueError("a football-field side column goes on the right")
        with _area(MX if left else MX + CW - sw, sw), chart_type:
            _panel_rows(s, side["panels"], top, bottom)
        area = _area(MX + sw + gap if left else MX, CW - sw - gap)
    else:
        area = contextlib.nullcontext()
    with area:
        if v2 and sl["layout"] == "football_field" and sl.get("columns"):
            _football_columns(s, sl, top, bottom)
        elif v2 and sl["layout"] == "bars":
            _bars(s, sl, top, bottom)
        elif sl["layout"] == "football_field":
            _football_field(s, sl, top, bottom, horizontal_bands, sl.get("strip") if v2 else None, v2)
        elif sl["layout"] == "tables":
            if sl["panels"]:
                _tables(s, sl, top, bottom, column_fallback, v2)
        else:
            raise ValueError(f"unknown layout {sl['layout']!r}")
    _footer(s, deck, page)
    return slide_xml(s)


def slide_xml(s):
    return (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><p:sld {NS}><p:cSld><p:spTree><p:nvGrpSpPr>'
            '<p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr><p:grpSpPr><a:xfrm><a:off x="0" y="0"/>'
            '<a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr>'
            f'{"".join(s.parts)}</p:spTree></p:cSld><p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:sld>')


def _theme_xml():
    t, f = THEME, THEME["font"]
    clr = lambda n, c: f'<a:{n}><a:srgbClr val="{c}"/></a:{n}>'
    scheme = (clr("dk1", "000000") + clr("lt1", "FFFFFF") + clr("dk2", t["primary"]) + clr("lt2", t["grey_faint"])
              + clr("accent1", t["primary"]) + clr("accent2", t["accent"]) + clr("accent3", t["primary_mid"])
              + clr("accent4", t["accent_light"]) + clr("accent5", t["grey"]) + clr("accent6", t["grey_light"])
              + clr("hlink", t["accent"]) + clr("folHlink", t["primary_mid"]))
    solid = '<a:solidFill><a:schemeClr val="phClr"/></a:solidFill>'
    ln = lambda w: f'<a:ln w="{w}">{solid}</a:ln>'
    return ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><a:theme '
            'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" name="House"><a:themeElements>'
            f'<a:clrScheme name="House">{scheme}</a:clrScheme><a:fontScheme name="House">'
            f'<a:majorFont><a:latin typeface="{_attr(t.get("font_title", f))}"/><a:ea typeface=""/><a:cs typeface=""/></a:majorFont>'
            f'<a:minorFont><a:latin typeface="{_attr(f)}"/><a:ea typeface=""/><a:cs typeface=""/></a:minorFont></a:fontScheme>'
            f'<a:fmtScheme name="House"><a:fillStyleLst>{solid * 3}</a:fillStyleLst>'
            f'<a:lnStyleLst>{ln(6350)}{ln(12700)}{ln(19050)}</a:lnStyleLst>'
            f'<a:effectStyleLst>{"<a:effectStyle><a:effectLst/></a:effectStyle>" * 3}</a:effectStyleLst>'
            f'<a:bgFillStyleLst>{solid * 3}</a:bgFillStyleLst></a:fmtScheme></a:themeElements>'
            '<a:objectDefaults/><a:extraClrSchemeLst/></a:theme>')


_EMPTY_TREE = ('<p:cSld{name}><p:spTree><p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>'
               '<p:grpSpPr/></p:spTree></p:cSld>')
_CT = "application/vnd.openxmlformats-officedocument."


_RENDER_LOCK = threading.Lock()  # a style swaps module globals: every render, styled or not, runs alone


def render(spec: dict, out: Path, *args, **kwargs) -> None:
    with _RENDER_LOCK:
        token = _ADVANCES.set({})
        try:
            return _render(spec, out, *args, **kwargs)
        finally:
            _ADVANCES.reset(token)


def _render(spec: dict, out: Path, size=(1600, 900), *, horizontal_bands=False, column_fallback=False,
           style=None) -> None:
    """Writes `spec` (slide spec v1 or v2) as a native .pptx at `out`, width 12192000 EMU and the aspect ratio of
    `size` (pixels; default 16:9). Raises ValueError if content cannot fit.
    horizontal_bands opts into the experimental football-field layout for short groups; column_fallback into a
    tall-panel-beside-a-stack layout for tables slides that fit neither side by side nor stacked.
    Spec v2 adds, and only v2 honours: a football-field `strip`, table `spanners`, `grid` and `bullets` panels and
    panel `row`s (docs/design/slide-spec.md). A v1 spec renders exactly as before, whatever extra keys it carries.
    style: a house-style profile (dict, JSON path, or bundled slug in firm_memory/styles; docs/design/house-style.md)
    that overrides THEME, margins, type sizes, row pitch, heading, notes and footer. None draws the default house."""
    h = round(W * size[1] / size[0])
    if spec.get("spec") not in (1, 2):
        raise ValueError("expected slide spec v1 or v2")
    deck = spec.get("deck") or {}
    v2 = spec["spec"] == 2
    saved = _use_style(load_style(style), h) if style is not None else None
    try:
        slides = [_slide_xml(sl, deck, i, h, horizontal_bands, column_fallback, v2)
                  for i, sl in enumerate(spec["slides"], 1)]
        if _LADDER:
            slides = [_ladder(x) for x in slides]
        write_package(slides, deck, h, out, subs=_SUBS)
    finally:
        if saved:
            globals().update(saved)


def _ladder(xml):
    """Opt-in (wave 5 AE, fit.calib.ladder): every run snapped down to the largest rung at or below its size, so the
    page shows at most 4 type sizes and nothing grows. Rungs: the title and subtitle as drawn, the page's body size
    (the smallest panel size within 10% of the largest the fit settled on) and the smallest size drawn below it
    (one-glyph marks excluded). _USED is mapped the same way, so callers see the panels' type after snapping."""
    sizes = lambda frag: [int(v) / 100 for v in re.findall(r'<a:rPr[^>]* sz="(\d+)"', frag)]
    named = lambda name: [z for sp in re.findall(r"<p:sp>.*?</p:sp>", xml, re.S) if f'name="{name}"' in sp for z in sizes(sp)]
    body = min(u for u in _USED if u >= 0.9 * max(_USED)) if _USED else BODY_PT
    runs = re.findall(r'<a:rPr[^>]* sz="(\d+)"(?:(?!</a:r>).)*?<a:t>([^<]*)</a:t>', xml, re.S)
    small = [int(v) / 100 for v, t in runs if int(v) / 100 < body and len(t.strip()) > 1]
    rungs = [max(named("Title"), default=TITLE_PT), max(named("Subtitle"), default=None), body, min(small, default=None)]
    rungs = sorted({r for r in rungs if r})[-_LADDER:]
    snap = lambda pt: max((r for r in rungs if r <= pt + 1e-9), default=pt)
    _USED[:] = [snap(u) for u in _USED]
    return re.sub(r'(<a:(?:rPr|endParaRPr)[^>]* sz=")(\d+)"', lambda m: f'{m.group(1)}{round(snap(int(m.group(2)) / 100) * 100)}"', xml)


def write_package(slides, deck, h, out, pictures=(), subs=None):
    """Package slide XML, with optional sequences of PNGs indexed by slide. `subs` ({real family: substitute}) goes
    into a custom document property that only to_png reads; Office ignores it and draws the real family."""
    files = {
        "ppt/theme/theme1.xml": _theme_xml(),
        "ppt/slideMasters/slideMaster1.xml": (
            f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><p:sldMaster {NS}>'
            + _EMPTY_TREE.format(name="").replace("<p:cSld>", '<p:cSld><p:bg><p:bgPr><a:solidFill><a:schemeClr val="bg1"/>'
                                                  '</a:solidFill><a:effectLst/></p:bgPr></p:bg>')
            + '<p:clrMap bg1="lt1" tx1="dk1" bg2="lt2" tx2="dk2" accent1="accent1" accent2="accent2" '
              'accent3="accent3" accent4="accent4" accent5="accent5" accent6="accent6" hlink="hlink" folHlink="folHlink"/>'
              '<p:sldLayoutIdLst><p:sldLayoutId id="2147483649" r:id="rId1"/></p:sldLayoutIdLst></p:sldMaster>'),
        "ppt/slideMasters/_rels/slideMaster1.xml.rels": _rels([
            ("rId1", RT + "slideLayout", "../slideLayouts/slideLayout1.xml"), ("rId2", RT + "theme", "../theme/theme1.xml")]),
        "ppt/slideLayouts/slideLayout1.xml": (
            f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><p:sldLayout {NS} type="blank" preserve="1">'
            + _EMPTY_TREE.format(name=' name="Blank"')
            + '<p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:sldLayout>'),
        "ppt/slideLayouts/_rels/slideLayout1.xml.rels": _rels([
            ("rId1", RT + "slideMaster", "../slideMasters/slideMaster1.xml")]),
        "ppt/presProps.xml": f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><p:presentationPr {NS}/>',
        "ppt/viewProps.xml": f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><p:viewPr {NS}/>',
        "ppt/tableStyles.xml": ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><a:tblStyleLst '
                                'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
                                'def="{5C22544A-7EE6-4342-B048-85BDC9FD1C3A}"/>'),
        "docProps/core.xml": (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><cp:coreProperties '
            'xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" '
            'xmlns:dc="http://purl.org/dc/elements/1.1/">'
            f'<dc:title>{esc(deck.get("company", ""))}</dc:title><dc:creator>{esc(deck.get("firm", ""))}</dc:creator>'
            '</cp:coreProperties>'),
        "docProps/app.xml": (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Properties '
            'xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties">'
            f'<Application>Firm Memory</Application><Slides>{len(slides)}</Slides></Properties>'),
        "_rels/.rels": _rels([
            ("rId1", RT + "officeDocument", "ppt/presentation.xml"),
            ("rId2", "http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties",
             "docProps/core.xml"),
            ("rId3", RT + "extended-properties", "docProps/app.xml")]
            + ([("rId4", RT + "custom-properties", "docProps/custom.xml")] if subs else [])),
    }
    if subs:
        files["docProps/custom.xml"] = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Properties '
            'xmlns="http://schemas.openxmlformats.org/officeDocument/2006/custom-properties" '
            'xmlns:vt="http://schemas.openxmlformats.org/officeDocument/2006/docPropsVTypes">'
            '<property fmtid="{D5CDD505-2E9C-101B-9397-08002B2CF9AE}" pid="2" name="RenderSubstitutes">'
            f'<vt:lpwstr>{esc(json.dumps(subs, sort_keys=True))}</vt:lpwstr></property></Properties>')
    prels = [("rId1", RT + "slideMaster", "slideMasters/slideMaster1.xml"), ("rId2", RT + "theme", "theme/theme1.xml"),
             ("rId3", RT + "presProps", "presProps.xml"), ("rId4", RT + "viewProps", "viewProps.xml"),
             ("rId5", RT + "tableStyles", "tableStyles.xml")]
    ids = ""
    for n, xml in enumerate(slides, 1):
        files[f"ppt/slides/slide{n}.xml"] = xml
        rels = [("rId1", RT + "slideLayout", "../slideLayouts/slideLayout1.xml")]
        for m, data in enumerate(pictures[n-1] if pictures else (), 1):
            filename = f"mark{m}.png" if n == 1 else f"mark{n}_{m}.png"
            files["ppt/media/" + filename] = data
            rels.append((f"rId{m+1}", RT + "image", "../media/" + filename))
        files[f"ppt/slides/_rels/slide{n}.xml.rels"] = _rels(rels)
        prels.append((f"rId{n + 10}", RT + "slide", f"slides/slide{n}.xml"))
        ids += f'<p:sldId id="{255 + n}" r:id="rId{n + 10}"/>'
    files["ppt/presentation.xml"] = (
        f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><p:presentation {NS} saveSubsetFonts="1">'
        '<p:sldMasterIdLst><p:sldMasterId id="2147483648" r:id="rId1"/></p:sldMasterIdLst>'
        f'<p:sldIdLst>{ids}</p:sldIdLst><p:sldSz cx="{W}" cy="{h}"/><p:notesSz cx="6858000" cy="9144000"/>'
        '</p:presentation>')
    files["ppt/_rels/presentation.xml.rels"] = _rels(prels)
    over = [("/ppt/presentation.xml", "presentationml.presentation.main+xml"),
            ("/ppt/slideMasters/slideMaster1.xml", "presentationml.slideMaster+xml"),
            ("/ppt/slideLayouts/slideLayout1.xml", "presentationml.slideLayout+xml"),
            ("/ppt/theme/theme1.xml", "theme+xml"),
            ("/ppt/presProps.xml", "presentationml.presProps+xml"),
            ("/ppt/viewProps.xml", "presentationml.viewProps+xml"),
            ("/ppt/tableStyles.xml", "presentationml.tableStyles+xml"),
            ("/docProps/app.xml", "extended-properties+xml")] + ([("/docProps/custom.xml", "custom-properties+xml")]
                                                                  if subs else [])
    over += [(f"/ppt/slides/slide{n}.xml", "presentationml.slide+xml") for n in range(1, len(slides) + 1)]
    files["[Content_Types].xml"] = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        + ('<Default Extension="png" ContentType="image/png"/>' if pictures else '')
        + "".join(f'<Override PartName="{p}" ContentType="{_CT}{c}"/>' for p, c in over)
        + '<Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>'
        '</Types>')
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", files.pop("[Content_Types].xml"))
        for name in sorted(files):
            z.writestr(zipfile.ZipInfo(name, (2026, 1, 1, 0, 0, 0)), files[name], zipfile.ZIP_DEFLATED)


# --- PNG via LibreOffice -------------------------------------------------------------------------------------

def _soffice():
    for c in (shutil.which("soffice"), "/opt/homebrew/bin/soffice", "/Applications/LibreOffice.app/Contents/MacOS/soffice"):
        if c and Path(c).exists():
            return c
    raise RuntimeError("LibreOffice (soffice) not found")


def render_substitutes(pptx) -> dict:
    """{real family: substitute} recorded by render(style=...) in the deck's custom properties; {} if none."""
    with zipfile.ZipFile(pptx) as z:
        if "docProps/custom.xml" not in z.namelist():
            return {}
        xml = z.read("docProps/custom.xml").decode()
    m = re.search(r'name="RenderSubstitutes"><vt:lpwstr>(.*?)</vt:lpwstr>', xml, re.S)
    return json.loads(unescape(m.group(1))) if m else {}


def _replacement_xcu(subs: dict) -> str:
    """LibreOffice user settings with a font replacement table (Tools > Options > Fonts, "always"): each real family
    is drawn in its substitute. A missing substitute falls back as LibreOffice would for any missing font."""
    q = lambda v: esc(v, {'"': '&quot;'})
    pairs = "".join(
        '<item oor:path="/org.openoffice.Office.Common/Font/Substitution/FontPairs">'
        f'<node oor:name="_{i}" oor:op="replace">'
        '<prop oor:name="Always" oor:op="fuse"><value>true</value></prop>'
        '<prop oor:name="OnScreenOnly" oor:op="fuse"><value>false</value></prop>'
        f'<prop oor:name="ReplaceFont" oor:op="fuse"><value>{q(a)}</value></prop>'
        f'<prop oor:name="SubstituteFont" oor:op="fuse"><value>{q(b)}</value></prop></node></item>'
        for i, (a, b) in enumerate(sorted(subs.items())))
    return ('<?xml version="1.0" encoding="UTF-8"?><oor:items xmlns:oor="http://openoffice.org/2001/registry" '
            'xmlns:xs="http://www.w3.org/2001/XMLSchema" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">'
            '<item oor:path="/org.openoffice.Office.Common/Font/Substitution">'
            '<prop oor:name="Replacement" oor:op="fuse"><value>true</value></prop></item>' + pairs + '</oor:items>')


# faces LibreOffice already draws in a bundled metric twin (Liberation, Carlito, Caladea): left alone so renders hold
LO_METRIC_TWINS = {"Arial", "Helvetica", "Times New Roman", "Courier New", "Calibri", "Cambria"}


def _font_files(families) -> list:
    """Installed font files for these families (via fontconfig, if present): LibreOffice on macOS may see only its
    bundled faces, so a profile carries copies of the rest."""
    fc = shutil.which("fc-list")
    if not fc or not families:
        return []
    want = {f.lower() for f in families}
    out = subprocess.run([fc, "-f", "%{family}\t%{file}\n"], capture_output=True, text=True).stdout
    return sorted({ln.split("\t")[1] for ln in out.splitlines() if "\t" in ln
                   and want & {f.strip().lower() for f in ln.split("\t")[0].split(",")}})


def _profile(td: Path, pptx: Path, *, prefer_installed: tuple[str, ...] = ()) -> str:
    """A private LibreOffice profile, with the deck's font substitutes; returns its -env:UserInstallation value."""
    subs = render_substitutes(pptx)
    if subs:
        (td / "profile" / "user").mkdir(parents=True, exist_ok=True)
        (td / "profile" / "user" / "registrymodifications.xcu").write_text(_replacement_xcu(subs))
    with zipfile.ZipFile(pptx) as z:
        named = {m for n in z.namelist() if n.startswith("ppt/") and n.endswith(".xml")
                 for m in re.findall(r'typeface="([^"+][^"]*)"', z.read(n).decode("utf-8", "ignore"))}
    files = _font_files((named | set(subs.values())) - LO_METRIC_TWINS.difference(prefer_installed))
    if files:
        (td / "profile" / "user" / "fonts").mkdir(parents=True, exist_ok=True)
        for f in files:
            shutil.copy(f, td / "profile" / "user" / "fonts")
    return f"-env:UserInstallation={(td / 'profile').as_uri()}"


def to_pdf(pptx: Path, outdir: Path, *, prefer_installed: tuple[str, ...] = ()) -> Path:
    """The whole deck as PDF through LibreOffice with the deck's substitutes (check drawn faces with pdffonts)."""
    pptx, outdir = Path(pptx), Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as td:
        profile = _profile(Path(td), pptx, prefer_installed=prefer_installed)
        r = subprocess.run([_soffice(), profile, "--headless", "--convert-to", "pdf", "--outdir",
                            str(outdir), str(pptx)], capture_output=True, text=True, timeout=300)
    pdf = outdir / (pptx.stem + ".pdf")
    if r.returncode or not pdf.is_file() or not pdf.stat().st_size:
        raise RuntimeError(f"LibreOffice did not export {pptx.name}: {r.stderr.strip()[-300:]}")
    return pdf


def to_png(pptx: Path, outdir: Path, width: int = 1600) -> list[Path]:
    """One PNG per slide, at the deck's aspect ratio: renders single-slide copies of the deck with LibreOffice headless (private profile)."""
    pptx, outdir = Path(pptx), Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(pptx) as z:
        parts = {n: z.read(n) for n in z.namelist()}
    pres = parts["ppt/presentation.xml"].decode()
    # shortcut: assumes <p:sldId .../> tags as written by render(); upgrade to an XML parse for foreign decks.
    ids = re.findall(r"<p:sldId [^>]*/>", pres)
    cx, cy = map(int, re.search(r'<p:sldSz cx="(\d+)" cy="(\d+)"', pres).groups())
    filt = ('png:impress_png_Export:{"PixelWidth":{"type":"long","value":"%d"},'
            '"PixelHeight":{"type":"long","value":"%d"}}' % (width, round(width * cy / cx)))
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        copies = []
        for i, sid in enumerate(ids, 1):
            one = re.sub(r"<p:sldIdLst>.*?</p:sldIdLst>", f"<p:sldIdLst>{sid}</p:sldIdLst>", pres, flags=re.S)
            c = td / f"{pptx.stem}-{i}.pptx"
            with zipfile.ZipFile(c, "w", zipfile.ZIP_DEFLATED) as z:
                for n, data in parts.items():
                    z.writestr(n, one if n == "ppt/presentation.xml" else data)
            copies.append(c)
        r = subprocess.run([_soffice(), _profile(td, pptx), "--headless",
                            "--convert-to", filt, "--outdir", str(td / "png"), *map(str, copies)],
                           capture_output=True, text=True, timeout=300)
        pngs = []
        for c in copies:
            src = td / "png" / (c.stem + ".png")
            if not src.exists() or not src.stat().st_size:
                raise RuntimeError(f"LibreOffice did not render {c.name}: {r.stderr.strip()[-300:]}")
            pngs.append(Path(shutil.move(src, outdir / src.name)))
    return pngs
