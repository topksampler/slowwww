import sys, certifi
certifi.where = lambda: '/root/.ccr/ca-bundle.crt'
import asyncio, edge_tts
async def main(text, out, vtt):
    c = edge_tts.Communicate(text, "en-US-AndrewNeural", rate="+5%", boundary="SentenceBoundary")
    sub = edge_tts.SubMaker()
    with open(out, "wb") as f:
        async for ch in c.stream():
            if ch["type"] == "audio": f.write(ch["data"])
            elif ch["type"].endswith("Boundary"): sub.feed(ch)
    open(vtt, "w").write(sub.get_srt())
asyncio.run(main(sys.argv[1], sys.argv[2], sys.argv[3]))
