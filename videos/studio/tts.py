import sys, json, certifi, os
if os.path.exists('/root/.ccr/ca-bundle.crt'): certifi.where = lambda: '/root/.ccr/ca-bundle.crt'
import asyncio, edge_tts
async def main(text, out, voice, rate):
    c = edge_tts.Communicate(text, voice, rate=rate, boundary="WordBoundary"); words = []
    with open(out + ".mp3", "wb") as f:
        async for ch in c.stream():
            if ch["type"] == "audio": f.write(ch["data"])
            elif ch["type"] == "WordBoundary": words.append([ch["text"], ch["offset"] / 1e7, ch["duration"] / 1e7])
    json.dump(words, open(out + ".json", "w"))
asyncio.run(main(sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else "en-US-AndrewNeural", sys.argv[4] if len(sys.argv) > 4 else "+0%"))
