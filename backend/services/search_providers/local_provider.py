import logging
import asyncio
import json
import re
from pathlib import Path
from typing import Any, Dict, List

import httpx
import requests

from backend.services.search_providers.base import SearchProvider

logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).parent.parent.parent.parent
BILIBILI_COOKIES = PROJECT_ROOT / "bilibili_cookies.txt"


class LocalSearchProvider(SearchProvider):

    name = "local"

    def __init__(self):
        self._yt_dlp_available = False
        self._bilibili_cookies: Dict[str, str] = {}

    async def initialize(self) -> bool:
        try:
            proc = await asyncio.create_subprocess_exec(
                "yt-dlp", "--version",
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            await proc.communicate()
            self._yt_dlp_available = proc.returncode == 0
            if self._yt_dlp_available:
                logger.info("LocalSearchProvider initialized — yt-dlp available")
        except FileNotFoundError:
            logger.warning("yt-dlp not found — LocalSearchProvider disabled")
            return False

        self._bilibili_cookies = self._load_bilibili_cookies()
        if self._bilibili_cookies:
            logger.info(f"Bilibili cookies loaded ({len(self._bilibili_cookies)} entries)")

        return self._yt_dlp_available

    def is_available(self) -> bool:
        return self._yt_dlp_available

    async def search(self, query: str, **kwargs) -> Dict[str, Any]:
        if not self._yt_dlp_available:
            return {"success": False, "error": "yt-dlp not available", "results": [], "count": 0, "provider": self.name}

        platform = kwargs.pop("platform", "bilibili")

        if platform == "bilibili":
            return await self._search_bilibili(query, **kwargs)
        return await self._search_ytdlp(query, platform, **kwargs)

    async def _search_bilibili(self, query: str, **kwargs) -> Dict[str, Any]:
        page = kwargs.get("page", 1)
        max_results = kwargs.get("max_results", 10)

        # 尝试 Bilibili Web API（使用 httpx 异步，完整浏览器 Headers）
        headers = {
            "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Referer": "https://www.bilibili.com",
            "Accept": "application/json, text/plain, */*",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
            "Accept-Encoding": "gzip, deflate, br",
            "Connection": "keep-alive",
            "Sec-Fetch-Dest": "empty",
            "Sec-Fetch-Mode": "cors",
            "Sec-Fetch-Site": "same-origin",
        }

        # 尝试 PC Web API
        try:
            async with httpx.AsyncClient(timeout=12, follow_redirects=True) as client:
                resp = await client.get(
                    "https://api.bilibili.com/x/web-interface/search/type",
                    params={"keyword": query, "search_type": "video", "page": page, "pagesize": max_results},
                    headers=headers,
                    cookies=self._bilibili_cookies if self._bilibili_cookies else None,
                )

            if resp.status_code != 200:
                raise ValueError(f"Bilibili Web API HTTP {resp.status_code}")

            data = resp.json()
            if data.get("code") != 0:
                raise ValueError(f"Bilibili API error code {data.get('code')}: {data.get('message', '')}")

            videos = self._parse_bilibili_web_results(data)
            if videos:
                return {"success": True, "results": videos, "count": len(videos), "provider": self.name}
            raise ValueError("Web API returned no results")

        except Exception as e:
            logger.warning(f"Bilibili Web API failed ({e}), trying mobile API")

        # 备用: B站移动端搜索 API
        try:
            mobile_headers = {
                "User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 16_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.0 Mobile/15E148 Safari/604.1",
                "Referer": "https://m.bilibili.com",
                "Accept": "application/json",
            }
            async with httpx.AsyncClient(timeout=12, follow_redirects=True) as client:
                resp = await client.get(
                    "https://m.bilibili.com/x/v2/search",
                    params={"keyword": query, "pn": page, "ps": max_results},
                    headers=mobile_headers,
                )

            if resp.status_code != 200:
                raise ValueError(f"Bilibili mobile API HTTP {resp.status_code}")

            data = resp.json()
            if data.get("code") != 0:
                raise ValueError(f"Bilibili mobile API code {data.get('code')}")

            items = data.get("data", {}).get("items", [])
            videos = []
            for item in items:
                if item.get("goto") != "av" and item.get("type") not in ("video", "av"):
                    continue
                title = re.sub(r"<[^>]+>", "", item.get("title", ""))
                pic = item.get("pic", item.get("cover", ""))
                if pic.startswith("//"):
                    pic = "https:" + pic
                bvid = item.get("bvid", item.get("param", ""))
                url = f"https://www.bilibili.com/video/{bvid}" if bvid else ""
                if not url:
                    continue
                videos.append({
                    "title": title,
                    "url": url,
                    "cover": pic,
                    "thumbnail": pic,
                    "description": item.get("desc", ""),
                    "platform": "bilibili",
                    "duration": self._format_duration(item.get("duration")),
                    "author": item.get("owner", {}).get("name", "") or item.get("author", ""),
                    "play": item.get("stat", {}).get("view", 0),
                    "views": item.get("stat", {}).get("view", 0),
                })

            if videos:
                return {"success": True, "results": videos, "count": len(videos), "provider": self.name}
            raise ValueError("Mobile API returned no results")

        except Exception as e:
            logger.warning(f"Bilibili mobile API failed ({e}), falling back to yt-dlp bilisearch")
            return await self._search_bilibili_ytdlp(query, max_results)

    def _parse_bilibili_web_results(self, data: dict) -> list:
        """解析 B站 Web API 返回的搜索结果"""
        videos = []
        for item in data.get("data", {}).get("result", []):
            title = re.sub(r"<[^>]+>", "", item.get("title", ""))
            pic = item.get("pic", "")
            if pic.startswith("//"):
                pic = "https:" + pic
            bvid = item.get("bvid", "")
            if not bvid:
                continue
            videos.append({
                "title": title,
                "url": f"https://www.bilibili.com/video/{bvid}",
                "cover": pic,
                "thumbnail": pic,
                "description": item.get("description", ""),
                "platform": "bilibili",
                "duration": item.get("duration", ""),
                "author": item.get("author", ""),
                "play": item.get("play", 0),
                "views": item.get("play", 0),
            })
        return videos

    async def _search_bilibili_ytdlp(self, query: str, max_results: int = 10) -> Dict[str, Any]:
        """使用 yt-dlp bilisearch 搜索 B站（无需 cookies）"""
        try:
            cmd = [
                "yt-dlp",
                "--flat-playlist",
                "--dump-json",
                "--no-warnings",
                f"bilisearch{max_results}:{query}",
            ]
            proc = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=30)

            videos = []
            for line in stdout.decode("utf-8", errors="ignore").strip().split("\n"):
                if not line.strip():
                    continue
                try:
                    item = json.loads(line)
                    title = item.get("title", "").strip()
                    if not title:
                        continue
                    thumbnail = item.get("thumbnail", "")
                    if not thumbnail and item.get("thumbnails"):
                        thumbnail = item["thumbnails"][-1].get("url", "")
                    videos.append({
                        "title": title,
                        "url": item.get("url") or item.get("webpage_url", ""),
                        "cover": thumbnail,
                        "thumbnail": thumbnail,
                        "description": item.get("description", ""),
                        "platform": "bilibili",
                        "duration": self._format_duration(item.get("duration")),
                        "author": item.get("uploader") or item.get("channel", ""),
                        "play": item.get("view_count", 0),
                        "views": item.get("view_count", 0),
                    })
                except json.JSONDecodeError:
                    continue

            if videos:
                return {"success": True, "results": videos, "count": len(videos), "provider": self.name}

            err = stderr.decode("utf-8", errors="ignore").strip()
            logger.error(f"yt-dlp bilisearch returned no results. stderr: {err}")
            return {"success": False, "error": "搜索无结果，请检查网络或尝试其他关键词", "results": [], "count": 0, "provider": self.name}

        except asyncio.TimeoutError:
            logger.error("yt-dlp bilisearch timed out")
            return {"success": False, "error": "搜索超时，请稍后重试", "results": [], "count": 0, "provider": self.name}
        except Exception as e:
            logger.error(f"yt-dlp bilisearch failed: {e}")
            return {"success": False, "error": str(e), "results": [], "count": 0, "provider": self.name}

    async def _search_ytdlp(self, query: str, platform: str, **kwargs) -> Dict[str, Any]:
        max_results = kwargs.get("max_results", 10)
        search_prefix = f"ytsearch{max_results}:"

        try:
            cmd = ["yt-dlp", "--flat-playlist", "--dump-json", "--no-warnings", f"{search_prefix}{query}"]
            proc = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=30)

            videos = []
            for line in stdout.decode("utf-8", errors="ignore").strip().split("\n"):
                if not line.strip():
                    continue
                try:
                    item = json.loads(line)
                    thumbnail = item.get("thumbnail", "")
                    if not thumbnail and item.get("thumbnails"):
                        thumbnail = item["thumbnails"][-1].get("url", "")
                    videos.append({
                        "title": item.get("title", ""),
                        "url": item.get("url") or item.get("webpage_url", ""),
                        "cover": thumbnail,
                        "thumbnail": thumbnail,
                        "description": item.get("description", ""),
                        "platform": platform,
                        "duration": self._format_duration(item.get("duration")),
                        "author": item.get("uploader") or item.get("channel", ""),
                        "play": item.get("view_count", 0),
                        "views": item.get("view_count", 0),
                    })
                except json.JSONDecodeError:
                    continue

            return {"success": True, "results": videos, "count": len(videos), "provider": self.name}

        except asyncio.TimeoutError:
            logger.error("yt-dlp search timed out")
            return {"success": False, "error": "Search timed out", "results": [], "count": 0, "provider": self.name}
        except Exception as e:
            logger.error(f"Local search failed: {e}")
            return {"success": False, "error": str(e), "results": [], "count": 0, "provider": self.name}

    def get_tools(self) -> List[Dict[str, Any]]:
        return [{
            "type": "function",
            "function": {
                "name": "video_search",
                "description": "Search for videos on YouTube and Bilibili.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "query": {"type": "string", "description": "Search keywords"},
                        "platform": {
                            "type": "string",
                            "enum": ["youtube", "bilibili"],
                            "description": "Platform to search. Defaults to bilibili.",
                        },
                        "page": {"type": "integer", "description": "Page number for pagination (default 1)"},
                    },
                    "required": ["query"],
                },
            },
        }]

    @staticmethod
    def _load_bilibili_cookies() -> Dict[str, str]:
        cookies = {}
        if not BILIBILI_COOKIES.exists():
            return cookies
        try:
            with open(BILIBILI_COOKIES) as f:
                for line in f:
                    line = line.strip()
                    if not line or line.startswith("#"):
                        continue
                    parts = line.split("\t")
                    if len(parts) >= 7:
                        cookies[parts[5]] = parts[6]
        except Exception as e:
            logger.warning(f"Failed to load bilibili cookies: {e}")
        return cookies

    @staticmethod
    def _format_duration(seconds) -> str:
        if not seconds:
            return ""
        s = int(seconds)
        h, remainder = divmod(s, 3600)
        m, sec = divmod(remainder, 60)
        if h > 0:
            return f"{h}:{m:02d}:{sec:02d}"
        return f"{m}:{sec:02d}"
