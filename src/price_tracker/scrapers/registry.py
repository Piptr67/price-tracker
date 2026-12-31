from price_tracker.scrapers.base import BaseScraper
from price_tracker.scrapers.browser import BrowserScraper
from price_tracker.scrapers.stores.cosibella import CosibellaScraper
from price_tracker.scrapers.stores.curaprox import CuraproxScraper
from price_tracker.scrapers.stores.doz import DozScraper
from price_tracker.scrapers.stores.gemini import GeminiScraper
from price_tracker.scrapers.stores.hair2go import Hair2GoScraper
from price_tracker.scrapers.stores.hebe import HebeScraper
from price_tracker.scrapers.stores.oliveyoung import OliveYoungScraper
from price_tracker.scrapers.stores.sephora import SephoraScraper
from price_tracker.scrapers.stores.skinseoul import SkinSeoulScraper
from price_tracker.scrapers.stores.stylevana import StylevanaScraper
from price_tracker.scrapers.stores.superpharm import SuperpharmScraper
from price_tracker.scrapers.stores.yesstyle import YesStyleScraper
from price_tracker.scrapers.stores.ziko import ZikoAptekaScraper, ZikoDermoScraper

SCRAPERS: dict[str, type[BaseScraper | BrowserScraper]] = {
    "cosibella": CosibellaScraper,
    "oliveyoung": OliveYoungScraper,
    "skinseoul": SkinSeoulScraper,
    "yesstyle": YesStyleScraper,
    "stylevana": StylevanaScraper,
    "sephora": SephoraScraper,
    "doz": DozScraper,
    "superpharm": SuperpharmScraper,
    "gemini": GeminiScraper,
    "curaprox": CuraproxScraper,
    "hebe": HebeScraper,
    "hair2go": Hair2GoScraper,
    "zikoapteka": ZikoAptekaScraper,
    "zikodermo": ZikoDermoScraper,
}
