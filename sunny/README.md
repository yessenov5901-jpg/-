# Sunny Duck and the Little Star (30 s, 1080x1920, 30 fps)

Final video: `out/sunny_duck_and_the_little_star.mp4`

- `scene.js` — three.js scene (soft clay look), camera shots 01–09, all animation as a pure function of time
- `timing.js` — beat times locked to the recorded vocals
- `render.mjs` — headless Chromium renderer: `node render.mjs - 1 0-899 --mp4 out/video_silent.mp4`
- `audio/mix.py` — places the ElevenLabs songs and "Look!" line, synthesizes plip, splashes and bridge bells, normalizes to -14 LUFS
- Mux: `ffmpeg -i out/video_silent.mp4 -i audio/mix.wav -map 0:v:0 -map 1:a:0 -c:v copy -c:a aac -b:a 256k out/sunny_duck_and_the_little_star.mp4`

Shots 07–09 (00:20–00:30) follow the completion proposed in chat, since the supplied storyboard ended after shot 06.
