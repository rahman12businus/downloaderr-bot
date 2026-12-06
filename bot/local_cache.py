"""Bounded local disk/tmpfs cache. Files are never loaded into RAM as bytes."""
import asyncio, hashlib, os, shutil, time
from pathlib import Path
from . import config
from .db import db

class LocalCache:
    def __init__(self):
        self.ssd = Path(config.CACHE_SSD_DIR)
        self.ram = Path(config.CACHE_RAM_DIR)
        self.locks = {}
        self.active = set()
        self.guard = asyncio.Lock()

    async def init(self):
        self.ssd.mkdir(parents=True, exist_ok=True)
        self.ram.mkdir(parents=True, exist_ok=True)
        rows = await db.cache_rows()
        known = set()
        for r in rows:
            p = Path(r["path"])
            if not p.is_file():
                await db.cache_delete(r["key"])
            else:
                known.add(str(p.resolve()))
        for base in (self.ssd, self.ram):
            for p in base.iterdir():
                # Touch only cache-managed hash files; never remove arbitrary user files.
                managed = len(p.name.split(".", 1)[0].removesuffix(".part")) == 64
                if p.is_file() and managed and str(p.resolve()) not in known:
                    try: p.unlink()
                    except OSError: pass
        await self.evict()

    @staticmethod
    def key(url, quality, info=None):
        info = info or {}
        extractor = info.get("extractor_key") or info.get("extractor") or ""
        source_id = info.get("id")
        identity = f"{extractor}:{source_id}" if source_id else url.strip()
        raw = f"{identity}|{quality}|v2|bestvideo+bestaudio/remux"
        return hashlib.sha256(raw.encode()).hexdigest()

    async def lock_for(self, key):
        async with self.guard:
            return self.locks.setdefault(key, asyncio.Lock())

    async def acquire(self, key):
        row = await db.cache_get(key)
        if not row:
            return None
        p = Path(row["path"])
        if not p.is_file():
            await db.cache_delete(key)
            return None
        self.active.add(key)
        await db.cache_touch(key)
        return p

    async def release(self, key):
        self.active.discard(key)

    async def store(self, key, source):
        source = Path(source)
        if not source.is_file() or source.stat().st_size <= 0:
            return False
        size = source.stat().st_size
        # Large files prefer tmpfs, but only when configured and free capacity is adequate.
        target_dir = self.ssd
        if size >= config.CACHE_RAM_THRESHOLD and config.CACHE_RAM_ENABLED:
            try:
                free = shutil.disk_usage(self.ram).free
                if free >= size + config.CACHE_RAM_RESERVE:
                    target_dir = self.ram
                    await self.evict_ram(required=size)
            except OSError:
                pass
        if target_dir == self.ssd:
            await self.evict(required=size)
            try:
                usage = shutil.disk_usage(self.ssd)
                if usage.free - size < config.CACHE_DISK_RESERVE:
                    return False
                used = sum(p.stat().st_size for p in self.ssd.iterdir() if p.is_file())
                if used + size > config.CACHE_SSD_MAX:
                    await self.evict(required=max(size, used + size - config.CACHE_SSD_MAX))
                    used = sum(p.stat().st_size for p in self.ssd.iterdir() if p.is_file())
                    if used + size > config.CACHE_SSD_MAX:
                        return False
            except OSError:
                return False
        dest = target_dir / f"{key}{source.suffix.lower()[:10]}"
        tmp = dest.with_name(dest.name + ".part")
        try:
            await asyncio.to_thread(shutil.copy2, source, tmp)
            os.replace(tmp, dest)
            await db.cache_put(key, str(dest), size, "ram" if target_dir == self.ram else "ssd")
            return True
        except Exception:
            try: tmp.unlink(missing_ok=True)
            except Exception: pass
            return False

    async def evict(self, required=0):
        rows = await db.cache_rows(tier="ssd")
        used = sum(int(r["size"] or 0) for r in rows)
        limit = config.CACHE_SSD_MAX
        for r in rows: # oldest access first
            if used + required <= limit:
                break
            if r["key"] in self.active:
                continue
            p = Path(r["path"])
            try:
                p.unlink(missing_ok=True)
                used -= int(r["size"] or 0)
                await db.cache_delete(r["key"])
            except OSError:
                continue

    async def evict_ram(self, required=0):
        rows = await db.cache_rows(tier="ram")
        try:
            cap = max(0, shutil.disk_usage(self.ram).total - config.CACHE_RAM_RESERVE)
        except OSError:
            return
        used = sum(int(r["size"] or 0) for r in rows)
        for r in rows:
            if used + required <= cap:
                break
            if r["key"] in self.active:
                continue
            try:
                Path(r["path"]).unlink(missing_ok=True)
                used -= int(r["size"] or 0)
                await db.cache_delete(r["key"])
            except OSError:
                continue

    async def stats(self):
        rows = await db.cache_rows()
        return {
            "files": len(rows),
            "ssd_bytes": sum(int(r["size"] or 0) for r in rows if r["tier"] == "ssd"),
            "ram_bytes": sum(int(r["size"] or 0) for r in rows if r["tier"] == "ram"),
        }

local_cache = LocalCache()
