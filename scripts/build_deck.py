#!/usr/bin/env python3
"""Build an editable academic slide deck from plan.json onto a template.

Usage:
  python build_deck.py --plan plan.json --template template.pptx --out presentation.pptx
                       [--deck starting.pptx] [--figures-dir DIR]

Modes:
  create (no --deck): build a fresh deck on --template, preserving master + layouts.
  edit   (--deck):    load the starting deck (which already carries the template),
                      then apply plan: slides with a valid "replace_index" are edited
                      in place (title/body/notes/source footer only); the rest are
                      appended as new slides.

Rules:
  - Never delete or rewrite the slide master / layouts; only add slides and fill
    placeholders.
  - Numbers and captions come verbatim from plan.json (copied from the paper by the
    agent).
  - Figures are inserted ONLY from real image files under --figures-dir; otherwise a
    labeled frame carrying the original figure reference is drawn (never a fake plot).
  - Every slide gets a "Source:" footer and speaker notes from plan.json.
"""
import argparse
import json
import os
import sys

try:
    from pptx import Presentation
    from pptx.util import Inches, Pt
    from pptx.enum.shapes import PP_PLACEHOLDER, MSO_SHAPE
    from pptx.enum.text import PP_ALIGN
    from pptx.dml.color import RGBColor
except Exception as e:  # noqa: BLE001
    sys.stderr.write(
        "python-pptx is required. Install with: pip install python-pptx\n"
        f"Original error: {e}\n"
    )
    sys.exit(2)

TITLE = PP_PLACEHOLDER.TITLE
CENTER_TITLE = PP_PLACEHOLDER.CENTER_TITLE
SUBTITLE = PP_PLACEHOLDER.SUBTITLE
TITLE_TYPES = {TITLE, CENTER_TITLE}
BODY_TYPES = {PP_PLACEHOLDER.BODY, PP_PLACEHOLDER.OBJECT}
PICTURE = PP_PLACEHOLDER.PICTURE


def placeholder_types(layout):
    return {ph.placeholder_format.type for ph in layout.placeholders}


def pick_layout(prs, role):
    role = (role or "").lower()
    layouts = prs.slide_layouts
    title_slide = section = two_content = title_content = any_title = None
    for L in layouts:
        name = (getattr(L, "name", "") or "").lower()
        types = placeholder_types(L)
        has_title = TITLE in types
        has_body = bool(types & BODY_TYPES)
        if ("title slide" in name) or ("标题" in name) or ("title" in name and not has_body):
            title_slide = title_slide or L
        if ("section" in name) or ("节标题" in name):
            section = section or L
        if ("two content" in name) or ("comparison" in name) or ("two" in name and len(types & BODY_TYPES) >= 2):
            two_content = two_content or L
        if has_title and has_body and title_content is None:
            title_content = L
        if has_title and any_title is None:
            any_title = L
    if role == "title" and title_slide:
        return title_slide
    if role == "section" and section:
        return section
    if role in ("two_column", "comparison", "split") and two_content:
        return two_content
    if title_content:
        return title_content
    if any_title:
        return any_title
    return layouts[0] if layouts else None


def find_placeholder(slide, wanted):
    for ph in slide.placeholders:
        if ph.placeholder_format.type in wanted:
            return ph
    return None


def set_title(slide, text):
    if not text:
        return False
    ph = find_placeholder(slide, TITLE_TYPES)
    if ph is not None:
        ph.text = text
        return True
    # fallback: add a text box at the top of the slide
    box = slide.shapes.add_textbox(Inches(0.5), Inches(0.3), Inches(9.0), Inches(0.9))
    box.text_frame.text = text
    for para in box.text_frame.paragraphs:
        for run in para.runs:
            run.font.size = Pt(28)
            run.font.bold = True
    return True


def fill_bullets(tf, bullets):
    tf.clear()
    for i, b in enumerate(bullets):
        if isinstance(b, dict):
            text = b.get("text", "")
            level = int(b.get("level", 0))
        else:
            text = str(b)
            level = 0
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.text = text
        p.level = min(level, 4)


def set_body(slide, bullets):
    if not bullets:
        return False
    bodies = [ph for ph in slide.placeholders if ph.placeholder_format.type in BODY_TYPES]
    if not bodies:
        box = slide.shapes.add_textbox(Inches(0.6), Inches(1.3), Inches(8.8), Inches(5.0))
        fill_bullets(box.text_frame, bullets)
        return True
    if len(bodies) == 1:
        fill_bullets(bodies[0].text_frame, bullets)
        return True
    # two content placeholders: split bullets roughly in half
    mid = (len(bullets) + 1) // 2
    fill_bullets(bodies[0].text_frame, bullets[:mid])
    fill_bullets(bodies[1].text_frame, bullets[mid:])
    return True


def set_subtitle(slide, bullets):
    """Fill the subtitle placeholder (title slide); fall back to a body text box."""
    if not bullets:
        return False
    ph = find_placeholder(slide, {SUBTITLE})
    if ph is not None:
        ph.text_frame.clear()
        joined = "\n".join(str(b.get("text", b) if isinstance(b, dict) else b) for b in bullets)
        ph.text_frame.text = joined
        return True
    return set_body(slide, bullets)


def add_figure(slide, figure, figures_dir):
    """Insert a real image if available, else an honest labeled frame."""
    if not figure:
        return False, "no figure requested"
    ref = figure.get("ref") or "Figure"
    caption = figure.get("caption") or ""
    image = figure.get("image") or ""
    img_path = os.path.join(figures_dir, image) if (figures_dir and image) else image
    if image and img_path and os.path.isfile(img_path):
        pic_ph = find_placeholder(slide, {PICTURE})
        try:
            if pic_ph is not None:
                pic_ph.insert_picture(img_path)
            else:
                slide.shapes.add_picture(img_path, Inches(6.6), Inches(1.6),
                                         width=Inches(5.6))
            return True, f"inserted {img_path}"
        except Exception as e:  # noqa: BLE001
            return False, f"picture insert failed: {e}"
    # honest placeholder frame: never a fabricated plot
    label = f"{ref}"
    if caption:
        label += f"\n{caption}"
    label += "\n[原始图未能自动提取；请从原文插入或按数据重绘]"
    frame = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE,
                                   Inches(6.6), Inches(1.6), Inches(5.6), Inches(3.6))
    tf = frame.text_frame
    tf.word_wrap = True
    tf.text = label
    for para in tf.paragraphs:
        para.alignment = PP_ALIGN.CENTER
    return False, f"placeholder frame for {ref}"


def add_source_footer(slide, sources):
    if not sources:
        return
    parts = []
    for s in sources:
        ref = s.get("ref") or s.get("kind") or "source"
        loc = s.get("location") or ""
        parts.append(f"{ref}" + (f" · {loc}" if loc else ""))
    txt = "Source: " + "; ".join(parts)
    box = slide.shapes.add_textbox(Inches(0.5), Inches(6.9), Inches(9.0), Inches(0.6))
    tf = box.text_frame
    tf.text = txt
    for para in tf.paragraphs:
        for run in para.runs:
            run.font.size = Pt(9)
            run.font.color.rgb = RGBColor(0x66, 0x66, 0x66)


def add_notes(slide, text):
    if text:
        slide.notes_slide.notes_text_frame.text = text


def build_slide(prs, slide_spec, figures_dir, mode):
    role = (slide_spec.get("role") or "content").lower()
    layout = pick_layout(prs, role)
    if layout is None:
        return None, "no layout available"
    slide = prs.slides.add_slide(layout)
    set_title(slide, slide_spec.get("title", ""))
    if role == "title":
        set_subtitle(slide, slide_spec.get("bullets", []))
    else:
        set_body(slide, slide_spec.get("bullets", []))
    ok, fig_note = add_figure(slide, slide_spec.get("figure"), figures_dir)
    add_source_footer(slide, slide_spec.get("sources", []))
    add_notes(slide, slide_spec.get("speaker_notes", ""))
    return slide, (fig_note if fig_note else "no figure")


def edit_slide(prs, slide_spec, figures_dir):
    idx = slide_spec.get("replace_index")
    if idx is None or not isinstance(idx, int) or idx < 0 or idx >= len(prs.slides):
        return None, "replace_index out of range, will append instead"
    slide = prs.slides[idx]
    role = (slide_spec.get("role") or "content").lower()
    set_title(slide, slide_spec.get("title", ""))
    if role == "title":
        set_subtitle(slide, slide_spec.get("bullets", []))
    else:
        set_body(slide, slide_spec.get("bullets", []))
    ok, fig_note = add_figure(slide, slide_spec.get("figure"), figures_dir)
    add_source_footer(slide, slide_spec.get("sources", []))
    add_notes(slide, slide_spec.get("speaker_notes", ""))
    return slide, (fig_note if fig_note else "no figure")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--plan", required=True)
    ap.add_argument("--template")
    ap.add_argument("--deck")
    ap.add_argument("--figures-dir")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    with open(args.plan, encoding="utf-8") as f:
        plan = json.load(f)

    mode = "edit" if args.deck else "create"
    source = args.deck if args.deck else args.template
    if not source:
        sys.stderr.write("either --template or --deck is required\n")
        return 2

    prs = Presentation(source)
    warnings = []
    figures_dir = args.figures_dir or ""

    for spec in plan.get("slides", []):
        if mode == "edit":
            slide, note = edit_slide(prs, spec, figures_dir)
            if slide is None:
                slide, note = build_slide(prs, spec, figures_dir, mode)
                warnings.append(f"slide {spec.get('index')}: {note} -> appended")
        else:
            slide, note = build_slide(prs, spec, figures_dir, mode)
        if note and note != "no figure":
            if "placeholder frame" in note or "failed" in note:
                warnings.append(f"slide {spec.get('index')}: {note}")

    out_dir = os.path.dirname(args.out)
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)
    prs.save(args.out)

    print(json.dumps({
        "mode": mode,
        "slides": len(list(prs.slides)),
        "out": args.out,
        "warnings": warnings,
    }, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
