# How the video is made

`playable-today.mp4` (1:56) is the real page (`web/`, Relate 1.5.0 in WebAssembly, the store opened
read-only from OPFS) driven in Chrome in real time: the owned set is ticked with the pointer, every answer is the
route query running in the tab, and nothing on the page is sped up or staged. The recorder adds presentation only:
a pointer, a camera (a CSS zoom of the whole page toward what is being talked about) and full-frame cards. The
figures on the cards are read from `eval/report.md` (the VGHF replay), `eval/agents5/scores.json` (the fresh
pre-registered AI run) and `docs/upstream/FILED.md` (the four Relate issues and the pull requests that fixed them),
never typed, and `record.mjs` stops if the narration and the reports disagree, or if the page does not show what a beat says it shows. The
terminal panels are the captured output of real commands (`capture.py`: our CLI, Relate's own CLI on the same file
and statement, and our MCP server over stdio), shown as captured with colour added.

The store's first open in Chrome can take a while on a loaded machine (copying the store into OPFS), so the
recorder opens the page and waits for it to be ready before the screencast starts; a persistent profile in
`work/profile` keeps the OPFS copy between runs. The header's "ready in … s" is that run's real open time.

The voice is synthetic: Kokoro, run locally (voice `af_heart`, speed 1.08). The music is generated from sine waves
by `music.py`, so it has no licence of its own. Captions are burned in word by word with the caption tool of
[ffmpeg-skill](https://github.com/kajisho5/ffmpeg-skill) (MIT), in Geist (`fonts/`, SIL OFL). The pipeline is
the one from an earlier entry of ours (Tensile), adapted.

```
powershell -File demo/video/setup_tts.ps1                                  # once: a venv and the 350 MB voice model, in %LOCALAPPDATA%\tensile-tts
git clone https://github.com/kajisho5/ffmpeg-skill <dir>                   # once: the caption tool (commit 6e42a79)
python -m playable.export && python tools/web_assets.py                    # the browser store, web/public/data
powershell -File demo/video/make.ps1 -Skill <dir>                          # everything below, about 10 min
```

`make.ps1` runs, in order: `tts.py` (script.json to `work/audio`; unchanged lines are kept), `capture.py` (real
command output to `work/term.json`), `record.mjs` (serves `web/`, drives Chrome, frames to `work/frames`),
`music.py` (needs NumPy) and `assemble.py` (frames, voice and ducked music to an mp4 at -16 LUFS, then the
captions; needs ffmpeg with libass). It writes `playable-today.mp4` and `playable-today.srt`.

To change a word, edit `script.json`: `text` is the caption and `say` what the voice is given, where it needs
help (numbers and initials are spelled out there). `captions: false` marks a beat whose card already shows the
words. Each beat has an action of the same name in `record.mjs`, which starts with the narration; the next beat
waits for both. `work/` is not committed.
