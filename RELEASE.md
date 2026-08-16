# SubVela v0.1.1 — Release Notes

## ✨ New Features

### Translated-Only Subtitle Display
After translating subtitles, you can now toggle the view to show **only the translated text** without the original language. This gives a cleaner preview when you only need the target language output.

### Plain Text (.txt) Export
A new **TXT export option** has been added alongside the existing formats. This exports the subtitle content as plain text — ideal for extracting a content script, voiceover draft, or readable transcript without any timing or formatting data.

---

## 🐛 Bug Fixes

### Audio Controls Not Responding
Fixed an issue where the volume/sound controls could intermittently fail to display correctly or become unadjustable during playback.

### Second Video Upload Corruption
Resolved a bug where loading a second video after completing the full workflow on a first video could result in corrupted or incorrectly rendered preview. The video pipeline now properly resets state between sessions.

---

## 🔧 Under the Hood

### Updated Bundled Binaries

| Component | Version |
|-----------|---------|
| **FFmpeg / FFprobe** | 9.0.1 full build ([gyan.dev](https://www.gyan.dev/ffmpeg/builds/)) |
| **libmpv** | Shinchiro 20260814 build ([mpv-winbuild-cmake](https://github.com/shinchiro/mpv-winbuild-cmake)) |

These updates bring improved codec support, better hardware acceleration compatibility, and general stability improvements to both the video processing and playback engines.

---
