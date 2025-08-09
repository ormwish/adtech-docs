import asyncio
import logging
from datetime import datetime
from pathlib import Path
from typing import List, Optional, Dict
import re
import typer
from lxml import etree
from pydantic import BaseModel, Field, HttpUrl, ConfigDict, field_serializer
from aiohttp import ClientSession, TCPConnector, ClientTimeout
from aiohttp_retry import RetryClient

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

app = typer.Typer()

class BaseVastModel(BaseModel):
    model_config = ConfigDict(
        frozen=True,
        strict=True,
        validate_assignment=True,
        extra="forbid",
        arbitrary_types_allowed=False
    )

class VastSettings(BaseVastModel):
    max_retries: int = Field(default=3, ge=1)
    timeout: int = Field(default=60, ge=1)
    dns_cache_ttl: int = Field(default=300, ge=0)
    connection_limit: int = Field(default=100, ge=1)
    ssl_verify: bool = True

    class Config:
        env_prefix = "VAST_"

class VastClientError(Exception):
    """Base exception for VAST client errors"""
    pass

class VastParsingError(VastClientError):
    """Raised when XML parsing fails"""
    pass

class VastNetworkError(VastClientError):
    """Raised when network requests fail"""
    pass

class VastImpression(BaseVastModel):
    url: HttpUrl
    id: Optional[str] = None

class VastTracking(BaseVastModel):
    event: str = Field(min_length=1)
    url: HttpUrl

class VastMedia(BaseVastModel):
    url: HttpUrl
    type: str = Field(min_length=1)
    width: int = Field(ge=0)
    height: int = Field(ge=0)
    bitrate: int = Field(ge=0)
    delivery: str = Field(min_length=1)

    @field_serializer('bitrate')
    def serialize_bitrate(self, value: int) -> int:
        return max(0, value)

class VastAd(BaseVastModel):
    id: str
    duration: str
    skip_offset: str
    tracking_events: List[VastTracking]
    media_files: List[VastMedia]
    impression_urls: List[VastImpression]
    error_url: Optional[HttpUrl] = None

    @field_serializer('duration')
    def serialize_duration(self, duration: str) -> int:
        return parse_duration(duration)

def parse_duration(duration: str) -> int:
    if not duration:
        return 0
    pattern = r'^(?:(\d+):)?(?:(\d+):)?(\d+(?:\.\d+)?)?$'
    match = re.match(pattern, duration)
    if not match:
        return 0
    hours, minutes, seconds = match.groups()
    total_seconds = 0
    if hours:
        total_seconds += int(hours) * 3600
    if minutes:
        total_seconds += int(minutes) * 60
    if seconds:
        total_seconds += float(seconds)
    return int(total_seconds)

class VastClient:
    def __init__(self, settings: Optional[VastSettings] = None):
        self.settings = settings or VastSettings()
        self._original_vast = None
        self._session = None
        self._retry_client = None
        self.parser = etree.XMLParser(
            remove_blank_text=True,
            resolve_entities=False,
            strip_cdata=True,
            recover=True
        )

    async def __aenter__(self):
        connector = TCPConnector(
            limit=self.settings.connection_limit,
            ttl_dns_cache=self.settings.dns_cache_ttl,
            ssl=self.settings.ssl_verify
        )
        timeout = ClientTimeout(total=self.settings.timeout)
        self._session = ClientSession(
            connector=connector,
            timeout=timeout,
            trust_env=True
        )
        self._retry_client = RetryClient(
            client_session=self._session,
            retry_attempts=self.settings.max_retries
        )
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self._retry_client:
            await self._retry_client.close()
        if self._session:
            await self._session.close()

    async def fetch_vast(self, url: str, headers: Dict[str, str]) -> str:
        logger.debug(f"Fetching VAST from {url}")
        try:
            async with self._retry_client.get(url, headers=headers) as response:
                if response.status != 200:
                    logger.error(f"Failed to fetch VAST: HTTP {response.status}")
                    raise VastNetworkError(f"Failed to fetch VAST: HTTP {response.status}")
                vast_response = await response.text()
                self._original_vast = vast_response
                return vast_response
        except Exception as e:
            logger.error(f"Network error while fetching VAST: {str(e)}")
            raise VastNetworkError(f"Network error: {str(e)}")

    def parse_vast(self, vast_xml: str) -> VastAd:
        logger.debug("Parsing VAST XML")
        try:
            vast_xml = vast_xml.strip().lstrip('\ufeff')
            tree = etree.fromstring(vast_xml.encode('utf-8'), parser=self.parser)
            logger.debug(f"VAST XML parsed successfully")
            logger.debug(etree.tostring(tree, pretty_print=True).decode('utf-8'))
            ad = tree.find('.//Ad')
            if ad is None:
                raise VastParsingError("No Ad element found in VAST response")
                
            linear = tree.find('.//Linear')
            duration = tree.find('.//Duration')
            
            tracking_events = [
                VastTracking(
                    event=tracking.get('event'),
                    url=tracking.text
                )
                for tracking in tree.findall('.//Tracking')
                if tracking.text
            ]
            
            media_files = [
                VastMedia(
                    url=media.text,
                    type=media.get('type', ''),
                    width=int(media.get('width', 0)),
                    height=int(media.get('height', 0)),
                    bitrate=int(media.get('bitrate', 0)),
                    delivery=media.get('delivery', '')
                )
                for media in tree.findall('.//MediaFile')
                if media.text
            ]
            
            impression_urls = [
                VastImpression(
                    url=imp.text,
                    id=imp.get('id', '')
                )
                for imp in tree.findall('.//Impression')
                if imp.text
            ]
            
            error_node = tree.find('.//Error')
            error_url = error_node.text if error_node is not None else None

            return VastAd(
                id=ad.get('id', ''),
                duration=duration.text if duration is not None else "0",
                skip_offset=linear.get('skipoffset', '') if linear is not None else '',
                tracking_events=tracking_events,
                media_files=media_files,
                impression_urls=[imp for imp in impression_urls if imp.url],
                error_url=error_url
            )
        except etree.ParseError as e:
            logger.error(f"XML parsing error: {str(e)}")
            raise VastParsingError(f"XML parsing error: {str(e)}")

async def save_response(vast_ad: VastAd, output_dir: Path, format: str):
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_dir.mkdir(parents=True, exist_ok=True)
    
    if format == 'json':
        output_file = output_dir / f"vast_response_{timestamp}.json"
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write(vast_ad.model_dump_json(indent=2))

@app.command()
def main(
    uri: str = typer.Option(..., envvar="VAST_CLIENT_URI", help="VAST URL to fetch"),
    user_agent: str = typer.Option(
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        envvar="VAST_CLIENT_UA",
        help="User-Agent header"
    ),
    x_forwarded_for: str = typer.Option(
        "127.0.0.1",
        envvar="VAST_CLIENT_XFF",
        help="X-Forwarded-For header"
    ),
    output_dir: Path = typer.Option(
        "vast_responses",
        help="Directory to save responses",
        envvar="VAST_CLIENT_OUTPUT_DIR"
    ),
    format: str = typer.Option(
        "json",
        help="Output format (json or txt)",
        envvar="VAST_CLIENT_FORMAT"
    ),
    debug: bool = typer.Option(
        False,
        help="Enable debug mode",
        envvar="VAST_CLIENT_DEBUG"
    )
) -> None:
    if debug:
        logging.getLogger().setLevel(logging.DEBUG)

    headers = {
        "User-Agent": user_agent,
        "X-Forwarded-For": x_forwarded_for,
        "Accept": "*/*",
        "Accept-Language": "en-US,en;q=0.9",
        "Accept-Encoding": "gzip, deflate, br"
    }

    settings = VastSettings()
    
    async def process_vast():
        async with VastClient(settings) as client:
            try:
                vast_xml = await client.fetch_vast(uri, headers)
                vast_ad = client.parse_vast(vast_xml)
                await save_response(vast_ad, output_dir, format)
                
                if debug:
                    debug_file = output_dir / f"vast_original_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xml"
                    debug_file.write_text(vast_xml, encoding='utf-8')
                
                return vast_ad
            except VastClientError as e:
                logger.error(f"VAST client error: {str(e)}")
                typer.echo(f"Error: {str(e)}", err=True)
                raise typer.Exit(1)

    vast_ad = asyncio.run(process_vast())
    
    typer.echo(f"\nResponse saved to {output_dir}")
    typer.echo("\n## VAST Ad Details")
    typer.echo(f"Ad ID: {vast_ad.id}")
    typer.echo(f"Duration (seconds): {vast_ad.duration}")
    typer.echo(f"Skip Offset: {vast_ad.skip_offset}")

if __name__ == "__main__":
    app()