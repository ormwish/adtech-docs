"""1. Test VastTracking dataclass
   - Create instance with valid data
   - Verify attributes

2. Test VastMedia dataclass
   - Create instance with valid data
   - Test integer conversions
   - Test default values

3. Test VastAd dataclass
   - Test required fields
   - Test optional error_url
   - Test list handling

4. Test VastClient class
   - Test constructor with/without session
   - Mock fetch_vast responses
   - Test error handling
   - Test parse_vast XML parsing
"""
import pytest
import aiohttp
from unittest.mock import Mock, AsyncMock
import xml.etree.ElementTree as ET

from client import VastTracking, VastMedia, VastAd, VastClient

def test_vast_tracking():
    tracking = VastTracking(event="start", url="http://example.com/track")
    assert tracking.event == "start"
    assert tracking.url == "http://example.com/track"

def test_vast_media():
    media = VastMedia(
        url="http://example.com/video.mp4",
        type="video/mp4",
        width=1920,
        height=1080,
        bitrate=2000,
        delivery="progressive"
    )
    assert media.url == "http://example.com/video.mp4"
    assert media.width == 1920
    assert media.height == 1080
    assert media.bitrate == 2000
    assert media.delivery == "progressive"

def test_vast_ad():
    ad = VastAd(
        id="ad123",
        duration="00:00:30",
        skip_offset="00:00:05",
        tracking_events=[],
        media_files=[],
        impression_urls=[],
        error_url=None
    )
    assert ad.id == "ad123"
    assert ad.duration == "00:00:30"
    assert ad.skip_offset == "00:00:05"
    assert isinstance(ad.tracking_events, list)
    assert isinstance(ad.media_files, list)
    assert isinstance(ad.impression_urls, list)
    assert ad.error_url is None

@pytest.mark.asyncio
async def test_vast_client_fetch():
    mock_session = AsyncMock()
    mock_response = AsyncMock()
    mock_response.status = 200
    mock_response.textimport pytest
import aiohttp
from unittest.mock import Mock, AsyncMock
import xml.etree.ElementTree as ET

from client import VastTracking, VastMedia, VastAd, VastClient

def test_vast_tracking():
    tracking = VastTracking(event="start", url="http://example.com/track")
    assert tracking.event == "start"
    assert tracking.url == "http://example.com/track"

def test_vast_media():
    media = VastMedia(
        url="http://example.com/video.mp4",
        type="video/mp4",
        width=1920,
        height=1080,
        bitrate=2000,
        delivery="progressive"
    )
    assert media.url == "http://example.com/video.mp4"
    assert media.width == 1920
    assert media.height == 1080
    assert media.bitrate == 2000
    assert media.delivery == "progressive"

def test_vast_ad():
    ad = VastAd(
        id="ad123",
        duration="00:00:30",
        skip_offset="00:00:05",
        tracking_events=[],
        media_files=[],
        impression_urls=[],
        error_url=None
    )
    assert ad.id == "ad123"
    assert ad.duration == "00:00:30"
    assert ad.skip_offset == "00:00:05"
    assert isinstance(ad.tracking_events, list)
    assert isinstance(ad.media_files, list)
    assert isinstance(ad.impression_urls, list)
    assert ad.error_url is None

@pytest.mark.asyncio
async def test_vast_client_fetch():
    mock_session = AsyncMock()
    mock_response = AsyncMock()
    mock_response.status = 200
    mock_response.text