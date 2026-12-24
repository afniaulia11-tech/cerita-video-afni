import argparse
import asyncio
import json
import math
import os
import subprocess
import textwrap
from pathlib import Path

ROOT = Path(__file__).resolve().parent

ALLOWED_VOICES = {"id-ID-GadisNeural", "id-ID-ArdiNeural"}
ALLOWED_CUES = {
    "zoom_in",
    "pan_kanan",
    "pan_kiri",
    "shake_tiup",
    "pull_out",
    "static_medium",
}
ALLOWED_STAGES = {
    "rumah_jerami",
    "rumah_ranting",
    "rumah_bata",
    "cerobong_asap",
    "default",
}

THEMES = {
    "tiga_babi": {
        "title": "Tiga Babi Kecil (Versi Percakapan)",
        "palette": ["#14362d", "#2d6a4f", "#f9c74f"],
        "scenes": [
            {"id": "tb1", "speaker": "Narator", "voice": "id-ID-GadisNeural", "cue": "zoom_in", "stage": "rumah_jerami", "line": "Tiga babi kecil keluar hutan. Babi pertama cepat membuat rumah jerami, meski kakaknya khawatir mudah roboh."},
            {"id": "tb2", "speaker": "Babi Kedua", "voice": "id-ID-ArdiNeural", "cue": "pan_kanan", "stage": "rumah_ranting", "line": "Aku bikin rumah ranting saja, lebih cepat! Sementara babi ketiga menyusun bata dengan sabar."},
            {"id": "tb3", "speaker": "Serigala", "voice": "id-ID-ArdiNeural", "cue": "shake_tiup", "stage": "rumah_jerami", "line": "Buka pintunya! Kalau tidak, aku tiup rumah jerami dan ranting ini sampai roboh!"},
            {"id": "tb4", "speaker": "Babi Ketiga", "voice": "id-ID-GadisNeural", "cue": "static_medium", "stage": "rumah_bata", "line": "Silakan tiup rumah bata kami! Ini kokoh dan tidak akan roboh."},
            {"id": "tb5", "speaker": "Narator", "voice": "id-ID-GadisNeural", "cue": "pull_out", "stage": "cerobong_asap", "line": "Serigala mencoba masuk lewat cerobong, lalu kabur. Semua belajar bahwa kerja keras itu penting."},
        ],
    },
    "hewan_kasur": {
        "title": "Hewan Ternak di Kasur",
        "palette": ["#1c2541", "#3a506b", "#f4a261"],
        "scenes": [
            {"id": "h1", "speaker": "Narator", "voice": "id-ID-GadisNeural", "cue": "zoom_in", "stage": "default", "line": "Lima anak monyet melompat di kasur, lalu satu jatuh dan terbentur."},
            {"id": "h2", "speaker": "Dokter", "voice": "id-ID-ArdiNeural", "cue": "static_medium", "stage": "default", "line": "Dokter berpesan: jangan ada lagi yang melompat di kasur!"},
            {"id": "h3", "speaker": "Mama", "voice": "id-ID-GadisNeural", "cue": "pull_out", "stage": "default", "line": "Sekarang semua hewan sudah turun dan siap tidur nyenyak."},
        ],
    },
}


def load_external_themes():
    themes_dir = ROOT / "themes"
    if not themes_dir.exists():
        return
    for path in sorted(themes_dir.glob("*.json")):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            key = str(data.get("theme_key") or path.stem).strip()
            palette = data.get("palette") or ["#14362d", "#2d6a4f", "#f9c74f"]
            if len(palette) < 3:
                palette = ["#14362d", "#2d6a4f", "#f9c74f"]
            scenes = data.get("scenes") or []
            if not scenes:
                continue
            THEMES[key] = {
                "title": str(data.get("title") or key),
                "palette": palette[:3],
                "scenes": scenes,
            }
        except Exception as exc:
            print(f"[WARN] Gagal memuat {path.name}: {exc}")


def hex_rgb(value: str):
    value = value.lstrip("#")
    if len(value) != 6:
        return (20, 54, 45)
    return tuple(int(value[i:i + 2], 16) for i in (0, 2, 4))


def load_font(size: int):
    from PIL import ImageFont

    paths = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    ]
    for path in paths:
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def fmt_srt(sec: float) -> str:
    ms = int(round(max(0.0, sec) * 1000))
    return (
        f"{ms // 3600000:02d}:{(ms % 3600000) // 60000:02d}:"
        f"{(ms % 60000) // 1000:02d},{ms % 1000:03d}"
    )


def duration_of(path: Path) -> float:
    try:
        val = float(subprocess.check_output(
            [
                "ffprobe", "-v", "error", "-show_entries", "format=duration",
                "-of", "default=noprint_wrappers=1:nokey=1", str(path),
            ],
            text=True,
        ).strip())
        return max(1.0, val)
    except Exception:
        return 3.0


def try_paste_png(img, stage: str, w: int, h: int) -> bool:
    from PIL import Image

    candidates = [
        ROOT / "assets" / f"{stage}.png",
        ROOT / "assets" / "default.png",
    ]
    for path in candidates:
        if path.exists():
            try:
                sprite = Image.open(path).convert("RGBA")
                sprite.thumbnail((int(w * 0.72), int(h * 0.34)))
                x = (w - sprite.width) // 2
                y = int(h * 0.44)
                img.paste(sprite, (x, y), sprite)
                return True
            except Exception:
                pass
    return False


def draw_stage_props(draw, scene, w: int, h: int, frame: int, accent):
    stage = scene.get("stage", "default")
    if stage not in ALLOWED_STAGES:
        stage = "default"

    base_y = int(h * 0.64)
    draw.rectangle((0, base_y, w, h), fill=(22, 48, 36))

    if stage == "rumah_jerami":
        draw.rounded_rectangle((w // 2 - 230, base_y - 250, w // 2 + 230, base_y), radius=24, fill=(217, 179, 92), outline=(255, 255, 255), width=4)
        draw.polygon([(w // 2 - 270, base_y - 240), (w // 2, base_y - 410), (w // 2 + 270, base_y - 240)], fill=(234, 179, 8))
    elif stage == "rumah_ranting":
        draw.rounded_rectangle((w // 2 - 230, base_y - 260, w // 2 + 230, base_y), radius=24, fill=(146, 102, 62), outline=(255, 255, 255), width=4)
        draw.polygon([(w // 2 - 270, base_y - 250), (w // 2, base_y - 420), (w // 2 + 270, base_y - 250)], fill=(120, 78, 44))
    elif stage == "rumah_bata":
        draw.rounded_rectangle((w // 2 - 240, base_y - 290, w // 2 + 240, base_y), radius=18, fill=(185, 74, 58), outline=(255, 255, 255), width=5)
        draw.polygon([(w // 2 - 285, base_y - 280), (w // 2, base_y - 450), (w // 2 + 285, base_y - 280)], fill=(127, 29, 29))
    elif stage == "cerobong_asap":
        draw.rounded_rectangle((w // 2 - 240, base_y - 290, w // 2 + 240, base_y), radius=18, fill=(185, 74, 58), outline=accent, width=4)
        draw.rectangle((w // 2 + 95, base_y - 430, w // 2 + 185, base_y - 280), fill=(100, 116, 139))
        smoke_y = int(base_y - 460 - ((frame * 6) % 180))
        draw.ellipse((w // 2 + 100, smoke_y - 45, w // 2 + 190, smoke_y + 45), fill=(226, 232, 240))
    else:
        pulse = int(95 + 32 * abs(math.sin(frame * 0.35)))
        draw.ellipse((w // 2 - pulse, int(h * 0.44) - pulse, w // 2 + pulse, int(h * 0.44) + pulse), fill=accent, outline=(255, 255, 255), width=6)


def draw_characters_cue(draw, scene, w: int, h: int, frame: int):
    stage = scene.get("stage", "default")
    base_y = int(h * 0.64)
    speaker = str(scene.get("speaker", ""))

    if stage in ("rumah_jerami", "rumah_ranting", "rumah_bata", "cerobong_asap"):
        for i in range(3):
            bx = int(w * 0.20) + i * 78
            by = base_y - 38 - int(10 * abs(math.sin(frame * 0.25 + i)))
            draw.ellipse((bx - 28, by - 28, bx + 28, by + 28), fill=(251, 113, 133), outline=(255, 255, 255), width=3)

        wolf_offset = int(min(220, frame * 3.5)) if stage == "cerobong_asap" else 0
        wx = int(w * 0.82) + wolf_offset
        wy = base_y - 46
        if wx < w + 80:
            draw.ellipse((wx - 36, wy - 36, wx + 36, wy + 36), fill=(100, 116, 139), outline=(255, 255, 255), width=3)

    ring_color = (250, 204, 21) if "Serigala" in speaker else (74, 222, 128)
    pulse = int(16 + 8 * abs(math.sin(frame * 0.4)))
    draw.ellipse((w - 115 - pulse, 142 - pulse, w - 115 + pulse, 142 + pulse), fill=ring_color)


async def render_theme(theme_name: str, w: int = 1080, h: int = 1920, fps: int = 24):
    import edge_tts
    from PIL import Image, ImageDraw, ImageFilter

    if theme_name not in THEMES:
        raise ValueError(f"Tema '{theme_name}' tidak ditemukan. Pilihan: {list(THEMES.keys())}")

    theme = THEMES[theme_name]
    c1, c2, accent = [hex_rgb(color) for color in theme["palette"]]
    out_dir = ROOT / "output"
    tmp_dir = ROOT / "tmp" / theme_name
    out_dir.mkdir(parents=True, exist_ok=True)
    tmp_dir.mkdir(parents=True, exist_ok=True)

    srt_entries, concat_lines, timing_cues, cursor = [], [], [], 0.0
    title_font, meta_font, subtitle_font = load_font(40), load_font(28), load_font(38)

    for idx, scene in enumerate(theme["scenes"], 1):
        scene_id = str(scene.get("id", f"s{idx}"))
        speaker = str(scene.get("speaker", "Narator"))
        line = str(scene.get("line", "")).strip()
        cue = scene.get("cue", "static_medium")
        if cue not in ALLOWED_CUES:
            cue = "static_medium"
        stage = scene.get("stage", "default")
        if stage not in ALLOWED_STAGES:
            stage = "default"
        voice = scene.get("voice", "id-ID-GadisNeural")
        voices_to_try = [voice] if voice in ALLOWED_VOICES else []
        voices_to_try.extend(["id-ID-GadisNeural", "id-ID-ArdiNeural"])

        audio = tmp_dir / f"{scene_id}.m4a"
        segment = tmp_dir / f"{scene_id}.mp4"

        audio_ok = False
        for candidate in voices_to_try:
            try:
                await edge_tts.Communicate(line, voice=candidate).save(str(audio))
                if audio.exists() and audio.stat().st_size > 500:
                    audio_ok = True
                    break
            except Exception:
                pass
        if not audio_ok:
            subprocess.run(
                ["ffmpeg", "-y", "-f", "lavfi", "-i", "anullsrc=r=24000:cl=mono", "-t", "3", "-c:a", "aac", str(audio)],
                check=True,
            )

        duration = duration_of(audio)
        process = subprocess.Popen(
            [
                "ffmpeg", "-y", "-f", "image2pipe", "-vcodec", "png", "-r", str(fps),
                "-i", "-", "-i", str(audio), "-c:v", "libx264", "-pix_fmt", "yuv420p",
                "-c:a", "aac", "-b:a", "192k", "-shortest", str(segment),
            ],
            stdin=subprocess.PIPE,
        )

        total = max(1, int(math.ceil(duration * fps)))
        for frame in range(total):
            progress = frame / max(total - 1, 1)
            bg = Image.new("RGB", (w, h), c1)
            glow = Image.new("RGB", (w, h), c2)
            mask = Image.new("L", (w, h), 0)
            ImageDraw.Draw(mask).ellipse((w // 2 - 520, h // 2 - 560, w // 2 + 520, h // 2 + 120), fill=215)
            image = Image.composite(glow, bg, mask.filter(ImageFilter.GaussianBlur(140)))

            draw = ImageDraw.Draw(image)
            if not try_paste_png(image, stage, w, h):
                draw_stage_props(draw, scene, w, h, frame, accent)
            draw_characters_cue(draw, scene, w, h, frame)

            draw.rounded_rectangle((60, 86, w - 60, 198), radius=24, fill=(10, 15, 28), outline=accent, width=3)
            draw.text((92, 108), f"{theme['title']}  |  {speaker}", fill=accent, font=title_font)
            draw.text((92, 154), f"Stage: {stage}  •  Cue: {cue}", fill=(226, 232, 240), font=meta_font)

            subtitle = "\n".join(textwrap.wrap(line, 32))
            draw.rounded_rectangle((60, int(h * 0.79), w - 60, h - 120), radius=26, fill=(2, 6, 23), outline=accent, width=3)
            draw.multiline_text((92, int(h * 0.82)), subtitle, fill=(255, 255, 255), font=subtitle_font, spacing=12)

            zoom = 1.0 + (0.07 * progress if cue == "zoom_in" else (-0.07 * progress if cue == "pull_out" else 0.0))
            shake_x = int(28 * math.sin(frame * 1.9)) if cue == "shake_tiup" else 0
            zoom_w, zoom_h = int(w * zoom), int(h * zoom)
            left = max(0, min(max(0, zoom_w - w), (zoom_w - w) // 2 + shake_x))
            top = max(0, (zoom_h - h) // 2)
            image = image.resize((zoom_w, zoom_h)).crop((left, top, left + w, top + h))
            image.save(process.stdin, format="PNG")

        process.stdin.close()
        process.wait()

        srt_entries.append(f"{idx}\n{fmt_srt(cursor)} --> {fmt_srt(cursor + duration)}\n[{speaker}] {line}\n")
        timing_cues.append({
            "scene_index": idx,
            "id": scene_id,
            "speaker": speaker,
            "stage": stage,
            "cue": cue,
            "start_sec": round(cursor, 3),
            "end_sec": round(cursor + duration, 3),
            "duration_sec": round(duration, 3),
            "line": line,
        })
        cursor += duration
        concat_lines.append(f"file '{segment.resolve()}'")

    srt_out = out_dir / f"{theme_name}_id.srt"
    srt_out.write_text("\n".join(srt_entries), encoding="utf-8")

    timing_out = out_dir / f"{theme_name}_timing.json"
    timing_out.write_text(json.dumps({
        "theme": theme_name,
        "title": theme["title"],
        "resolution": [w, h],
        "fps": fps,
        "total_duration_sec": round(cursor, 3),
        "scenes": timing_cues,
    }, ensure_ascii=False, indent=2), encoding="utf-8")

    concat = tmp_dir / "concat.txt"
    concat.write_text("\n".join(concat_lines), encoding="utf-8")
    merged = tmp_dir / "merged.mp4"
    subprocess.run(
        ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat), "-c", "copy", str(merged)],
        check=True,
    )

    final_mp4 = out_dir / f"{theme_name}_9x16_hd.mp4"
    subprocess.run(
        [
            "ffmpeg", "-y", "-i", str(merged),
            "-vf", "eq=contrast=1.3:brightness=0.03:saturation=1.25,unsharp=5:5:1.15:5:5:0.0,vignette=PI/6",
            "-c:v", "libx264", "-crf", "19", "-preset", "veryfast",
            "-c:a", "aac", "-b:a", "192k", str(final_mp4),
        ],
        check=True,
    )
    print(f"Selesai: {final_mp4}, {srt_out}, {timing_out}")


def main():
    load_external_themes()

    parser = argparse.ArgumentParser()
    parser.add_argument("--theme", default="tiga_babi")
    parser.add_argument("--all-themes", action="store_true")
    parser.add_argument("--list-themes", action="store_true")
    args = parser.parse_args()

    if args.list_themes:
        print(json.dumps(list(THEMES.keys()), indent=2))
        return

    targets = list(THEMES.keys()) if args.all_themes else [args.theme]
    for theme_name in targets:
        asyncio.run(render_theme(theme_name))


if __name__ == "__main__":
    main()
