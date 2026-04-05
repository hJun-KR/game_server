import asyncio
import yt_dlp

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/123.0.0.0 Safari/537.36"
)

before_args = "-reconnect 1 -reconnect_streamed 1 -reconnect_delay_max 5 -nostdin"

default_http_headers = {
    "User-Agent": USER_AGENT,
    "Accept": "*/*",
    "Accept-Language": "en-US,en;q=0.9",
    "Origin": "https://www.youtube.com",
    "Referer": "https://www.youtube.com/",
}

ydl_opts = {
    "format": "bestaudio/best",
    "quiet": True,
    "nocheckcertificate": True,
    "extract_flat": False,
    "default_search": "ytsearch",
    "http_headers": default_http_headers,
    "extractor_args": {"youtube": {"player_client": ["android"]}},
}


async def get_youtube(url: str):
    loop = asyncio.get_running_loop()
    return await loop.run_in_executor(None, _get_youtube, url)


def _get_youtube(url: str):
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=False)
        if "entries" in info:
            info = info["entries"][0]

        if "url" not in info and "formats" in info:
            for f in info["formats"]:
                if f.get("acodec") != "none":
                    info["url"] = f["url"]
                    break

        headers = info.get("http_headers", {})
        merged = dict(default_http_headers)
        merged.update(headers)
        info["http_headers"] = merged
        return info
