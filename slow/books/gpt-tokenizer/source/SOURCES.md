Sources for the full edition (2026-10-16):
- video.en.vtt, video.info.json, video.webp: fetched with yt-dlp from https://www.youtube.com/watch?v=zduSFxRajkE (auto captions, metadata with chapter list, thumbnail)
- transcript.md: produced by `slow.py transcript` from video.en.vtt
- extra/: Karpathy's lecture.md, minbpe README and exercise.md from github.com/karpathy/minbpe
- minbpe code quoted in chapters and the appendix (MIT License)
- Chapter 7 outputs: a toy SentencePiece model trained on a few original sentences with Llama 2 style options
- Program outputs for tiktoken and ChatGPT are the numbers stated in the lecture (OpenAI's encoding files could not be downloaded from the sandbox)
- preview-manuscript/: the earlier preview edition, built from the written material only
