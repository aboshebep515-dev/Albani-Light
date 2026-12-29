#!/usr/bin/env python3
"""Apply the approved cool blue/white/gray palette to the extracted Albani UI source."""
from pathlib import Path
import colorsys
import re
import sys

root = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
if not (root / "src").is_dir():
    raise SystemExit(f"Expected project root with src/: {root}")

changed = []
for path in (root / "src").rglob("*"):
    if not path.is_file() or path.suffix not in {".tsx", ".ts", ".css"}:
        continue
    original = path.read_text(encoding="utf-8", errors="ignore")
    content = original
    content = content.replace("amber-", "sky-").replace("emerald-", "slate-")
    for old, new in (
        ("gold-gradient-text", "cool-gradient-text"),
        ("gold-gradient-border", "cool-gradient-border"),
        ("gold-gradient-bg", "cool-gradient-bg"),
        ("gold-glow-lg", "cool-glow-lg"),
        ("gold-glow", "cool-glow"),
        ("gold-badge", "cool-badge"),
    ):
        content = content.replace(old, new)

    def cool_hex(match):
        value = match.group(0)
        raw = value[1:]
        if len(raw) != 6:
            return value
        rgb = [int(raw[i:i + 2], 16) / 255 for i in (0, 2, 4)]
        hue, lightness, saturation = colorsys.rgb_to_hls(*rgb)
        degrees = hue * 360
        if not (18 <= degrees <= 175 and saturation >= 0.10):
            return value
        saturation = min(saturation, 0.34 if lightness < 0.16 else 0.48 if lightness < 0.38 else 0.62)
        shifted = colorsys.hls_to_rgb(215 / 360, lightness, saturation)
        return "#" + "".join(f"{round(channel * 255):02X}" for channel in shifted)

    content = re.sub(r"#[0-9A-Fa-f]{6}(?![0-9A-Fa-f])", cool_hex, content)

    if path.name == "index.css":
        content = content.replace("rgba(212, 175, 55, 0.25)", "rgba(58, 121, 209, 0.25)")
        content = content.replace("rgba(212, 175, 55, 0.35)", "rgba(58, 121, 209, 0.35)")
        content = content.replace("rgba(212, 175, 55, 0.2)", "rgba(96, 145, 205, 0.24)")
        content = content.replace("rgba(13, 38, 25, 0.92)", "rgba(20, 31, 48, 0.92)")
        content = content.replace("rgba(6, 18, 11, 0.97)", "rgba(8, 13, 22, 0.97)")
        content = content.replace("rgba(9, 27, 18, 0.78)", "rgba(12, 22, 37, 0.86)")

    rel = path.relative_to(root / "src").as_posix()
    visible_replacements = {
        "components/BottomNav.tsx": [("الشجرة الذهبية", "الشجرة العلمية")],
        "components/Navbar.tsx": [("الشجرة الذهبية", "الشجرة العلمية")],
        "components/GoldenTreeView.tsx": [
            ("الشجرة الذهبية", "الشجرة العلمية"),
            ("جذر الشجرة العلمية", "جذر الشجرة"),
            ("Main Golden Tree", "Main Scientific Tree"),
            ("REAL GOLDEN TREE ARTWORK", "SCIENTIFIC TREE ARTWORK"),
            ("GOLDEN TREE", "SCIENTIFIC TREE"),
            ("GOLDEN LEAF", "COOL LEAF"),
            ("GOLDEN MEDALLION", "COOL MEDALLION"),
            ("Golden Dust Ambient Background", "Cool Ambient Background"),
            ("الجذور الذهبية الممتدة", "الجذور الممتدة"),
            ("الجذع الذهبي الرئيسي العريض", "الجذع الرئيسي العريض"),
            ("الأوراق الذهبية الفاخرة", "الأوراق بتدرجات باردة"),
        ],
        "components/BooksView.tsx": [
            ("عرض الشجرة الذهبية التفاعلية الهرمية", "عرض الشجرة العلمية التفاعلية الهرمية"),
            ("الشجرة الذهبية الهرمية", "الشجرة العلمية الهرمية"),
        ],
        "components/CircularHomeNav.tsx": [
            ("الشجرة الذهبية", "الشجرة العلمية"),
            ("Outer Golden Compass Rings", "Outer Cool Compass Rings"),
            ("#D4AF37", "#3A79D1"),
        ],
        "components/SplashScreen.tsx": [("#D4AF37", "#3A79D1")],
        "utils/galleryCardRenderer.ts": [
            ("rgba(212, 175, 55, 0.035)", "rgba(96, 145, 205, 0.035)"),
            ("rgba(212, 175, 55, 0.17)", "rgba(58, 121, 209, 0.17)"),
        ],
    }
    for old, new in visible_replacements.get(rel, []):
        content = content.replace(old, new)

    if content != original:
        path.write_text(content, encoding="utf-8")
        changed.append(rel)

# Catch regressions that would leave the old palette in visible source styles.
scan = "\n".join(
    p.read_text(encoding="utf-8", errors="ignore")
    for p in (root / "src").rglob("*")
    if p.is_file() and p.suffix in {".tsx", ".ts", ".css"}
)
for forbidden in ("amber-", "emerald-", "gold-gradient-", "gold-glow", "#D4AF37", "#F59E0B", "#D97706", "212, 175, 55"):
    if forbidden in scan:
        raise SystemExit(f"Legacy palette token remains: {forbidden}")

print(f"COOL_THEME_APPLIED changed_files={len(changed)}")
for rel in changed:
    print(rel)
