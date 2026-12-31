Public technical documentation consulted 2026-12-31 UTC (no copyrighted media or paid standard retrieved; factual rules only, original implementation):
- Apple TN2310 AVFoundation Timecode Support https://developer.apple.com/library/archive/technotes/tn2310/_index.html — 29.97 drop label convention and boundary example.
- Microsoft AVEncVideoHeaderDropFrame https://learn.microsoft.com/en-us/windows/win32/codecapi/avencvideoheaderdropframe-property — 29.97 omission rule.
- Apple Timing Attributes https://developer.apple.com/documentation/professional-video-applications/timing-attributes — exact 1001/30000 and 1001/60000 frame durations.
- FFmpeg official timecode implementation documentation https://ffmpeg.org/doxygen/trunk/libavutil_2timecode_8c_source.html — confirms full-frame 59.94 four-label convention; no implementation copied.
This package is a limited text metadata convention, not a certification of every SMPTE representation or binary interop.
