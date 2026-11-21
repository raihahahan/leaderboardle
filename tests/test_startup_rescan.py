import asyncio
from datetime import datetime
from unittest.mock import AsyncMock

from telegram.error import TimedOut

from leaderboardle.bot import LeaderboardBot
from leaderboardle.config import SGT
from leaderboardle.db import Database
from leaderboardle.vision import Detection


def test_startup_rescan_reconciles_rejected_image(tmp_path, monkeypatch):
    db = Database(tmp_path / "test.sqlite3")
    today = datetime.now(SGT).date()
    db.stage_image(
        chat_id=-1,
        message_id=75,
        update_id=750,
        user_id=12,
        username="diver",
        display_name="Diver",
        sent_at=datetime.now(SGT),
        played_on=today,
        image=b"previously rejected image",
    )
    db.mark_image_result(-1, 75, "rejected")
    monkeypatch.setattr(
        "leaderboardle.bot.detect_result",
        lambda _: Detection("Krillion", 420, None, True, "fixture"),
    )
    bot = LeaderboardBot.__new__(LeaderboardBot)
    bot.db = db

    asyncio.run(bot._rescan_rejected_today())

    rows = db.leaderboard(-1, today)
    assert len(rows) == 1
    assert rows[0]["game"] == "Krillion"
    assert rows[0]["attempts"] == 420
    assert db.unresolved_images(today) == []


def test_telegram_image_download_retries_transient_timeout(monkeypatch):
    telegram_file = AsyncMock()
    telegram_file.download_as_bytearray.return_value = bytearray(b"image")
    media = AsyncMock()
    media.get_file.side_effect = [TimedOut("temporary"), telegram_file]
    sleep = AsyncMock()
    monkeypatch.setattr("leaderboardle.bot.asyncio.sleep", sleep)

    result = asyncio.run(LeaderboardBot._download_media(media))

    assert result == b"image"
    assert media.get_file.await_count == 2
    sleep.assert_awaited_once_with(1)
