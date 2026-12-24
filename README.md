# Cerita Video Generator

Generator video vertikal 9:16 untuk cerita berbahasa Indonesia. Program membuat narasi TTS, adegan animasi sederhana, subtitle SRT, timing JSON, dan file MP4.

## Persyaratan

- Python 3.10 atau lebih baru
- FFmpeg

## Instalasi

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Pastikan `ffmpeg` dan `ffprobe` tersedia pada `PATH`.

## Penggunaan

```bash
python main.py --list-themes
python main.py --theme tiga_babi
python main.py --theme hewan_kasur
python main.py --all-themes
```

Hasil tersedia di folder `output/`.
