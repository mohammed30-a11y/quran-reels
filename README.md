# quran-reels
Quran recitation reels, verse by verse (Abdul Basit Abdul Samad, Mujawwad).

## Make a week of reels
1. `./setup.sh`, then `python3 bg.py 84` (about 4 minutes; makes night, dawn and violet skies). A reel longer than 84 s needs a longer sky: `python3 bg.py 130 night`.
2. Read `weeks-done.txt` for the last verse done, and continue from the next one, in mushaf order.
3. Measure the verses (`https://everyayah.com/data/Abdul_Basit_Mujawwad_128kbps/SSSAAA.mp3`) and split them into 7 reels of about 45 to 75 s, always ending at the end of a verse and keeping verses that complete one meaning together. A long verse can be a reel by itself.
4. Draw test frames first: `python3 reel.py SURAH FROM TO night out/t.png --test </dev/null`. Look at them: every tanween and mark must show, and no text may touch the hills or the edges.
5. Render: `python3 reel.py SURAH FROM TO dawn out/002-016-017.mp4 </dev/null`. Rotate night, dawn, violet. For the first reel of a new surah add `basmala` at the end, except surah 1 (its verse 1) and surah 9 (none).
6. Never type or edit Quran text by hand: it comes from the quran-json package.
