# Cerita Video Generator

Program Python untuk membuat video cerita vertikal 9:16 dengan narasi teks-ke-suara bahasa Indonesia, animasi sederhana, subtitle SRT, dan data timing JSON.

## Yang dibutuhkan

- Python 3.10 atau lebih baru
- FFmpeg (termasuk `ffprobe`) yang bisa dijalankan dari terminal
- Koneksi internet saat membuat narasi suara. Suara dibuat oleh `edge-tts`.

### Instal FFmpeg

- **Windows:** instal FFmpeg dan tambahkan folder `bin` ke `PATH`.
- **macOS:** `brew install ffmpeg`
- **Ubuntu/Debian:** `sudo apt update && sudo apt install ffmpeg`

Verifikasi instalasi dengan menjalankan `ffmpeg -version` dan `ffprobe -version`.

## Instalasi program

Clone repositori, lalu masuk ke folder proyek:

```bash
git clone https://github.com/afniaulia11-tech/cerita-video-generator.git
cd cerita-video-generator
```

Buat virtual environment dan pasang dependensi:

**Linux/macOS**

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

**Windows PowerShell**

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
py -m pip install -r requirements.txt
```

## Jalankan

```bash
python main.py --list-themes
python main.py --theme tiga_babi
python main.py --theme hewan_kasur
python main.py --all-themes
```

Di Windows, gunakan `py main.py` sebagai pengganti `python main.py` bila perintah `python` tidak tersedia. Video MP4, subtitle SRT, dan timing JSON dibuat di folder `output/`. File hasil dan file sementara tidak dimasukkan ke Git.

## Membuat tema cerita sendiri

Tambahkan file JSON di folder `themes/`. Contohnya, lihat [`themes/contoh.json`](themes/contoh.json). Setiap adegan memiliki `id`, `speaker`, `voice`, `cue`, `stage`, dan `line`.

- `voice`: `id-ID-GadisNeural` atau `id-ID-ArdiNeural`
- `cue`: `zoom_in`, `pan_kanan`, `pan_kiri`, `shake_tiup`, `pull_out`, atau `static_medium`
- `stage`: `rumah_jerami`, `rumah_ranting`, `rumah_bata`, `cerobong_asap`, atau `default`

Nama tema berasal dari `theme_key` atau nama file JSON. Pilih tema dengan `python main.py --theme nama_tema`.

## Catatan

- Narasi memerlukan koneksi internet; hasil TTS dapat berbeda tergantung layanan suara.
- Jika TTS gagal, program akan membuat segmen dengan audio hening sebagai fallback.
- Gambar PNG opsional dapat diletakkan di folder `assets/` dengan nama sesuai stage, misalnya `rumah_bata.png`; `assets/default.png` digunakan sebagai fallback.
