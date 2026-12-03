#!/usr/bin/env bash
# Runs the same download engine from a cloud runner and records what actually happens.
set -u
mkdir -p diag

{
  echo "date=$(date -u +%FT%TZ)"
  echo "ip=$(curl -s --max-time 15 https://api.ipify.org || echo unknown)"
  echo "yt_dlp=$(yt-dlp --version 2>/dev/null || echo missing)"
  echo "ffmpeg=$(ffmpeg -version 2>/dev/null | head -1 || echo missing)"
  echo "deno=$(deno --version 2>/dev/null | head -1 || echo missing)"
} | tee diag/summary.txt

echo "--- YouTube metadata ---" | tee -a diag/summary.txt
yt-dlp --socket-timeout 25 --no-warnings -J \
  "https://www.youtube.com/watch?v=aqz-KE-bpKQ" > diag/yt_meta.json 2> diag/yt_meta.err
echo "youtube_metadata_exit=$?" | tee -a diag/summary.txt

echo "--- YouTube 360p download + merge ---" | tee -a diag/summary.txt
yt-dlp --socket-timeout 25 --no-warnings \
  -f "bv*[height<=360]+ba/b[height<=360]" --max-filesize 40M \
  -o "diag/yt_%(id)s.%(ext)s" \
  "https://www.youtube.com/watch?v=aqz-KE-bpKQ" > diag/yt_dl.log 2>&1
echo "youtube_download_exit=$?" | tee -a diag/summary.txt

echo "--- Archive.org authorized media ---" | tee -a diag/summary.txt
yt-dlp --socket-timeout 25 --no-warnings -f 1 \
  -o "diag/ia_%(title)s.%(ext)s" \
  "https://archive.org/details/BigBuckBunny_124" > diag/ia.log 2>&1
echo "archive_download_exit=$?" | tee -a diag/summary.txt

{
  echo "--- output files ---"
  ls -lh diag || true
  echo "--- tails ---"
  tail -n 8 diag/yt_meta.err diag/yt_dl.log diag/ia.log 2>/dev/null || true
} | tee -a diag/summary.txt
