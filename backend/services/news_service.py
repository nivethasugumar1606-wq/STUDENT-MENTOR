import datetime
import email.utils
import hashlib
import html
import json
import logging
import os
import re
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

from dotenv import load_dotenv

# Ensure environment variables are loaded
load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))
load_dotenv()

logger = logging.getLogger(__name__)

REFRESH_INTERVAL_SECONDS = 600  # 10 minutes

# Filter keywords for blogs, promotions, deals, and clickbait
BLOG_OR_PROMO_KEYWORDS = [
    "how to ", "how i ", "how we ", "tutorial", "guide to", "guide:",
    "my journey", "my experience", "lessons from", "i built", "i made",
    "why i ", "why we ", "why you should", "opinion:", "review:",
    "deal:", "deals", "coupon", "discount", "save $", "% off", "best buy",
    "promo", "gift guide", "cheap", "giveaway", "under $", "hands-on:",
    "unboxing", "gameplay", "trailer", "horoscope", "celebrity", "spoilers",
    "cast of", "movie review", "tv show", "wordle hint", "connections hint",
    "prime day", "best headphones", "best soundbars", "best tv", "best macbooks",
    "fitness and recovery gear"
]

HANGING_WORDS = {
    "for", "to", "and", "but", "only", "after", "it", "says", "with", "the", "a",
    "an", "of", "in", "on", "at", "by", "from", "as", "is", "are", "was", "were",
    "its", "their", "that", "this", "which", "who", "whom", "whose", "or", "so", "if"
}

# High-priority technology topic indicators
TOPIC_SCORES = {
    # AI & Machine Learning
    "artificial intelligence": 15, "ai": 12, "llm": 12, "gpt": 12, "openai": 14,
    "gemini": 12, "anthropic": 12, "deep learning": 10, "machine learning": 10,
    "neural": 8, "agentic": 12, "chatgpt": 12, "claude": 12, "copilot": 10,
    # Cybersecurity
    "cybersecurity": 12, "security vulnerability": 12, "zero-day": 12, "ransomware": 10,
    "malware": 10, "data breach": 10, "encryption": 9, "cve": 9,
    # Cloud & Infrastructure
    "cloud computing": 10, "aws": 9, "azure": 9, "google cloud": 9, "datacenter": 9,
    "kubernetes": 8, "infrastructure": 8, "serverless": 8,
    # Software Engineering & Dev
    "software": 8, "developer": 8, "programming": 9, "open-source": 9, "framework": 8,
    "compiler": 8, "github": 8, "api": 8, "rust": 8, "python": 8, "javascript": 7,
    # Major Tech Leaders & Platforms
    "nvidia": 10, "google": 8, "microsoft": 8, "apple": 8, "meta": 8, "amazon": 8,
    "intel": 7, "amd": 7, "tsmc": 8, "qualcomm": 7,
    # Major Announcements & Breakthroughs
    "announces": 8, "unveils": 8, "launches": 8, "breakthrough": 9, "releases": 7,
    "quantum": 9, "semiconductor": 9, "robotics": 8, "autonomous": 8
}

CATEGORY_IMAGES = {
    "ai": "https://images.unsplash.com/photo-1677442136019-21780ecad995?auto=format&fit=crop&w=1200&q=80",
    "cyber": "https://images.unsplash.com/photo-1550751827-4bd374c3f58b?auto=format&fit=crop&w=1200&q=80",
    "cloud": "https://images.unsplash.com/photo-1451187580459-43490279c0fa?auto=format&fit=crop&w=1200&q=80",
    "dev": "https://images.unsplash.com/photo-1555066931-4365d14bab8c?auto=format&fit=crop&w=1200&q=80",
    "quantum": "https://images.unsplash.com/photo-1635070041078-e363dbe005cb?auto=format&fit=crop&w=1200&q=80",
    "hardware": "https://images.unsplash.com/photo-1518770660439-4636190af475?auto=format&fit=crop&w=1200&q=80",
    "default": "https://images.unsplash.com/photo-1526374965328-7f61d4dc18c5?auto=format&fit=crop&w=1200&q=80"
}

RSS_FEEDS = [
    ("TechCrunch", "https://techcrunch.com/feed/"),
    ("The Verge", "https://www.theverge.com/rss/index.xml"),
    ("Ars Technica", "https://feeds.arstechnica.com/arstechnica/index"),
    ("Wired", "https://www.wired.com/feed/rss"),
    ("BBC Technology", "https://feeds.bbci.co.uk/news/technology/rss.xml")
]

INITIAL_FALLBACK_ARTICLES = [
    {
        "id": "siet-tn-ai-advancement-2026",
        "title": "Anthropic Introduces New Automated Security and Vulnerability Scanning Framework",
        "description": "Leading AI research laboratory deploys automated security scanner to help developers and open-source software projects proactively identify system vulnerabilities at scale.",
        "summary": "Anthropic has introduced an automated vulnerability scanning service for open-source software projects. The tool enables developers to proactively identify and resolve critical security vulnerabilities across repositories.",
        "pdfSummary": "Anthropic has launched an automated security scanner designed to assist open-source developers in identifying software vulnerabilities. The platform continuously monitors repositories to detect code anomalies and strengthen security across distributed software systems.",
        "url": "https://techcrunch.com/category/artificial-intelligence/",
        "imageUrl": "https://images.unsplash.com/photo-1677442136019-21780ecad995?auto=format&fit=crop&w=1200&q=80",
        "source": "TechCrunch",
        "published": "2026-10-21T11:30:00Z",
        "category": "Technology"
    },
    {
        "id": "siet-tn-quantum-computing-leap",
        "title": "Quantum Computing Researchers Demonstrate Real-Time Error Correction at Scale",
        "description": "Engineers achieve physical qubit coherence surpassing classical fault-tolerance thresholds, establishing new computational milestones for distributed scientific simulations.",
        "summary": "Researchers have demonstrated scalable real-time quantum error correction on physical qubits. This breakthrough overcomes historical fault-tolerance barriers, paving the way for practical high-performance quantum computing in scientific research.",
        "pdfSummary": "A major physics and engineering breakthrough has produced next-generation quantum processors with exponential error reduction. By surpassing classical fault-tolerance limits, the architecture establishes viable pathways for real-world scientific simulations, molecular modeling, and cryptographic research.",
        "url": "https://arstechnica.com/science/",
        "imageUrl": "https://images.unsplash.com/photo-1635070041078-e363dbe005cb?auto=format&fit=crop&w=1200&q=80",
        "source": "Ars Technica",
        "published": "2026-10-21T10:15:00Z",
        "category": "Technology"
    },
    {
        "id": "siet-tn-gemini-agentic-enterprise",
        "title": "Google Brings Autonomous Agentic AI Capabilities to Enterprise Cloud Workflows",
        "description": "Google announces expanded agentic capabilities for Gemini, empowering enterprise organizations to automate complex cross-platform business workflows and developer tasks securely.",
        "summary": "Google has expanded its Gemini platform with autonomous agentic AI capabilities for enterprise environments. The system enables organizations to automate complex multi-step workflows across cloud applications.",
        "pdfSummary": "Google has announced new agentic capabilities within the Gemini ecosystem for enterprise cloud computing. The architecture allows AI agents to plan, execute multi-step workflows, and coordinate securely across corporate applications and data systems.",
        "url": "https://techcrunch.com/enterprise/",
        "imageUrl": "https://images.unsplash.com/photo-1451187580459-43490279c0fa?auto=format&fit=crop&w=1200&q=80",
        "source": "TechCrunch",
        "published": "2026-10-21T09:00:00Z",
        "category": "Technology"
    },
    {
        "id": "siet-tn-semiconductor-architecture",
        "title": "Next-Gen 2-Nanometer Semiconductor Fab Commences Commercial Pilot Production",
        "description": "Leading semiconductor manufacturers achieve commercial yields on 2nm nanosheet architectures, delivering substantial performance and power efficiency enhancements for upcoming mobile and server chips.",
        "summary": "Semiconductor manufacturers have commenced commercial pilot production of 2-nanometer nanosheet chips. The advanced fabrication process offers significant performance gains and energy efficiency improvements for upcoming mobile devices and cloud servers.",
        "pdfSummary": "Commercial pilot production of next-generation 2-nanometer nanosheet semiconductors has commenced. Delivering up to thirty percent improved energy efficiency and accelerated processing capabilities, this fabrication milestone will power future mobile hardware, high-density servers, and AI acceleration.",
        "url": "https://arstechnica.com/gadgets/",
        "imageUrl": "https://images.unsplash.com/photo-1518770660439-4636190af475?auto=format&fit=crop&w=1200&q=80",
        "source": "Ars Technica",
        "published": "2026-10-21T07:45:00Z",
        "category": "Technology"
    },
    {
        "id": "siet-tn-open-source-developer-framework",
        "title": "Open Source Community Launches Unified High-Performance Systems Language Runtime",
        "description": "A collaborative open-source foundation releases a unified high-performance compiler and memory-safe runtime, streamlining cross-platform development across web, desktop, and embedded systems.",
        "summary": "The open-source developer community has launched a unified high-performance memory-safe runtime. The new toolchain streamlines cross-platform software development across modern web, desktop, and embedded systems with minimal overhead.",
        "pdfSummary": "An international consortium of open-source developers has released a memory-safe, high-performance compiler and runtime. Engineered for modern distributed systems, the toolchain combines native performance with robust memory safety, simplifying software development for engineering teams.",
        "url": "https://www.theverge.com/tech",
        "imageUrl": "https://images.unsplash.com/photo-1526374965328-7f61d4dc18c5?auto=format&fit=crop&w=1200&q=80",
        "source": "The Verge",
        "published": "2026-10-21T06:30:00Z",
        "category": "Technology"
    }
]


class TechNewsService:
    def __init__(self):
        self._lock = threading.Lock()
        self._scheduler_started = False
        self._stop_event = threading.Event()
        self._scheduler_thread = None

        now = datetime.datetime.now(datetime.timezone.utc)
        self._last_updated = now
        self._next_update = now + datetime.timedelta(seconds=REFRESH_INTERVAL_SECONDS)
        self._articles = list(INITIAL_FALLBACK_ARTICLES)
        self._seen_hashes = {a["id"] for a in INITIAL_FALLBACK_ARTICLES}
        self._previous_cycle_ids = set()
        self._is_refreshing = False
        self._last_error = None
        self._consecutive_failures = 0

    def start_scheduler(self):
        """Starts the background non-stop scheduler daemon."""
        with self._lock:
            if self._scheduler_started:
                return
            self._scheduler_started = True

        logger.info("Starting TechNewsService non-stop 10-minute background scheduler...")
        self._scheduler_thread = threading.Thread(
            target=self._scheduler_loop,
            name="TechNewsSchedulerThread",
            daemon=True
        )
        self._scheduler_thread.start()

    def _scheduler_loop(self):
        """Background daemon loop that fetches news continuously non-stop."""
        # Initial refresh on boot
        try:
            self.refresh_news()
        except Exception as e:
            logger.error("Initial news refresh failed: %s", e)

        while not self._stop_event.is_set():
            interrupted = self._stop_event.wait(timeout=REFRESH_INTERVAL_SECONDS)
            if interrupted:
                break
            try:
                logger.info("TechNewsService: 10-minute timer triggered. Refreshing live tech news...")
                self.refresh_news()
            except Exception as e:
                logger.error("TechNewsService refresh error in scheduler loop: %s", e)

    def refresh_news(self):
        """Fetches from live RSS feeds + NewsAPI, ranks, generates strict summaries, and updates state."""
        with self._lock:
            if self._is_refreshing:
                logger.info("TechNewsService refresh already in progress, skipping duplicate call.")
                return
            self._is_refreshing = True

        new_articles = []
        fetch_error = None

        try:
            raw_candidates = []

            # 1. Fetch from live tech RSS feeds (Always real-time and up-to-the-minute)
            rss_items = self._fetch_all_rss_feeds()
            raw_candidates.extend(rss_items)

            # 2. Fetch from NewsAPI if configured
            api_key = (os.getenv("NEWSAPI_KEY") or "").strip()
            if api_key:
                try:
                    newsapi_items = self._fetch_newsapi_data(api_key)
                    raw_candidates.extend(newsapi_items)
                except Exception as e:
                    logger.warning("NewsAPI secondary fetch skipped: %s", e)

            # 3. Filter, score, and deduplicate
            scored_candidates = []
            seen_urls = set()

            for item in raw_candidates:
                url = self._clean_url(item.get("url") or item.get("link") or "")
                source_name = self._clean_text(item.get("source") or "Tech News")
                if isinstance(source_name, dict):
                    source_name = self._clean_text(source_name.get("name") or "Tech News")
                title = self._clean_title(item.get("title", ""), source_name)
                desc = self._clean_text(item.get("description", ""))
                image_url = self._clean_url(item.get("imageUrl") or item.get("image") or "")
                dt = item.get("dt") or self._parse_date(item.get("publishedAt") or item.get("published") or "")

                if not title or not url or title.strip() == "[Removed]":
                    continue

                url_norm = url.lower().split("?")[0].rstrip("/")
                if url_norm in seen_urls:
                    continue
                seen_urls.add(url_norm)

                if self._is_spam_or_promo(title, desc):
                    continue

                article_hash = hashlib.sha256(f"{url_norm}|{title.lower()}".encode()).hexdigest()[:16]
                score = self._calculate_relevance(title, desc, source_name, dt)

                # Prioritize unseen & rotate previous cycle items
                if article_hash in self._previous_cycle_ids:
                    score -= 10
                elif article_hash not in self._seen_hashes:
                    score += 6

                # Fallback to smart themed Unsplash tech image if none provided
                if not image_url or not image_url.startswith("http"):
                    image_url = self._get_fallback_image(title, desc)

                scored_candidates.append({
                    "id": f"siet-tn-{article_hash}",
                    "hash": article_hash,
                    "title": title,
                    "description": desc,
                    "url": url,
                    "source": source_name,
                    "imageUrl": image_url,
                    "published": dt.isoformat(),
                    "dt": dt,
                    "score": score
                })

            if not scored_candidates:
                raise RuntimeError("No live tech articles passed filtering.")

            # Sort strictly date-wise and time-wise in descending order (newest articles first)
            scored_candidates.sort(key=lambda x: x["dt"], reverse=True)

            # Pick top articles ensuring source diversity (max 2 per publisher) in strict date/time order
            selected = []
            source_counts = {}
            for cand in scored_candidates:
                src_key = cand["source"].lower()
                count = source_counts.get(src_key, 0)
                if count < 2:
                    selected.append(cand)
                    source_counts[src_key] = count + 1
                if len(selected) >= 5:
                    break

            # If still fewer than 5, fill with remaining newest articles
            if len(selected) < 5:
                for cand in scored_candidates:
                    if cand not in selected:
                        selected.append(cand)
                    if len(selected) >= 5:
                        break

            # Ensure selected list is strictly sorted date-wise and time-wise (newest to oldest)
            selected.sort(key=lambda x: x["dt"], reverse=True)

            # 4. Generate strictly formatted 20-30 word modal summaries and 30-40 word PDF summaries
            final_articles = []
            for item in selected[:5]:
                short_summary, pdf_summary = self._generate_summaries(item["title"], item["description"], source_name=item["source"])
                final_articles.append({
                    "id": item["id"],
                    "title": item["title"],
                    "description": item["description"],
                    "summary": short_summary,
                    "pdfSummary": pdf_summary,
                    "url": item["url"],
                    "imageUrl": item["imageUrl"],
                    "source": item["source"],
                    "published": item["published"],
                    "category": "Technology"
                })

            # Double-check final articles are strictly in date-wise and time-wise descending order
            final_articles.sort(key=lambda x: self._parse_date(x.get("published")), reverse=True)
            new_articles = final_articles

        except Exception as e:
            fetch_error = str(e)
            logger.warning("TechNewsService refresh error: %s", e)

        # Update cache atomically under lock
        now = datetime.datetime.now(datetime.timezone.utc)
        with self._lock:
            self._is_refreshing = False
            self._last_updated = now
            self._next_update = now + datetime.timedelta(seconds=REFRESH_INTERVAL_SECONDS)

            if new_articles:
                self._previous_cycle_ids = {a["id"].replace("siet-tn-", "") for a in self._articles}
                self._articles = new_articles
                for a in new_articles:
                    self._seen_hashes.add(a["id"].replace("siet-tn-", ""))
                self._last_error = None
                self._consecutive_failures = 0
                logger.info("TechNewsService: Updated 5 latest live tech news articles (%s).", now.isoformat())
            else:
                self._last_error = fetch_error
                self._consecutive_failures += 1
                logger.warning("TechNewsService: Preserving %d previous articles due to fetch failure (%s).", len(self._articles), fetch_error)

    def _fetch_all_rss_feeds(self):
        """Fetches from top verified technology RSS feeds."""
        items = []
        for name, feed_url in RSS_FEEDS:
            try:
                req = urllib.request.Request(
                    feed_url,
                    headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"}
                )
                with urllib.request.urlopen(req, timeout=4) as resp:
                    content = resp.read()
                    root = ET.fromstring(content)
                    feed_items = root.findall(".//item") or root.findall(".//{http://www.w3.org/2005/Atom}entry")
                    for it in feed_items:
                        title = it.findtext("title") or it.findtext("{http://www.w3.org/2005/Atom}title") or ""
                        pub_raw = it.findtext("pubDate") or it.findtext("{http://www.w3.org/2005/Atom}published") or it.findtext("{http://www.w3.org/2005/Atom}updated") or ""
                        link = it.findtext("link") or ""
                        if not link:
                            link_elem = it.find("{http://www.w3.org/2005/Atom}link")
                            if link_elem is not None:
                                link = link_elem.attrib.get("href", "")
                        desc = it.findtext("description") or it.findtext("{http://www.w3.org/2005/Atom}summary") or ""
                        img = self._extract_rss_image(it)
                        dt = self._parse_date(pub_raw)

                        if title and link:
                            items.append({
                                "source": name,
                                "title": title,
                                "url": link,
                                "description": desc,
                                "imageUrl": img,
                                "dt": dt,
                                "publishedAt": dt.isoformat()
                            })
            except Exception as e:
                logger.debug("Feed fetch skipped for %s: %s", name, e)
        return items

    def _fetch_newsapi_data(self, api_key):
        """Fetches technology articles from NewsAPI ordered by publication date and time."""
        items = []
        urls = [
            f"https://newsapi.org/v2/top-headlines?category=technology&language=en&pageSize=30&apiKey={api_key}",
            f"https://newsapi.org/v2/everything?q=technology%20OR%20software%20OR%20ai&sortBy=publishedAt&language=en&pageSize=30&apiKey={api_key}"
        ]
        for url in urls:
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "SIET-LMS/2.0"})
                with urllib.request.urlopen(req, timeout=6) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
                    if data.get("status") == "ok":
                        for a in data.get("articles", []):
                            pub_str = a.get("publishedAt") or ""
                            dt = self._parse_date(pub_str)
                            items.append({
                                "source": a.get("source", {}).get("name") or "Tech News",
                                "title": a.get("title") or "",
                                "url": a.get("url") or "",
                                "description": a.get("description") or "",
                                "imageUrl": a.get("urlToImage") or "",
                                "dt": dt,
                                "publishedAt": pub_str or dt.isoformat()
                            })
                if len(items) >= 10:
                    break
            except Exception as e:
                logger.debug("NewsAPI query error for %s: %s", url[:50], e)
        return items

    def _extract_rss_image(self, item):
        """Extracts media enclosure or image URL from RSS XML element."""
        for tag in ["{http://search.yahoo.com/mrss/}content", "{http://search.yahoo.com/mrss/}thumbnail", "media:content", "media:thumbnail"]:
            elem = item.find(tag)
            if elem is not None and elem.attrib.get("url"):
                return elem.attrib["url"]
        enc = item.find("enclosure")
        if enc is not None and enc.attrib.get("type", "").startswith("image/") and enc.attrib.get("url"):
            return enc.attrib["url"]
        for desc_tag in ["description", "{http://purl.org/rss/1.0/modules/content/}encoded", "content", "{http://www.w3.org/2005/Atom}content"]:
            desc_elem = item.find(desc_tag)
            if desc_elem is not None and desc_elem.text:
                match = re.search(r'<img[^>]+src=["\']([^"\']+)["\']', desc_elem.text)
                if match:
                    return match.group(1)
        return ""

    def _get_fallback_image(self, title, desc):
        """Returns a high-resolution Unsplash photo based on topic."""
        text = f"{title.lower()} {desc.lower()}"
        if any(k in text for k in ["ai", "gpt", "model", "neural", "openai", "gemini", "anthropic"]):
            return CATEGORY_IMAGES["ai"]
        if any(k in text for k in ["cyber", "security", "breach", "hack", "malware", "vulnerability"]):
            return CATEGORY_IMAGES["cyber"]
        if any(k in text for k in ["cloud", "server", "aws", "azure", "infrastructure"]):
            return CATEGORY_IMAGES["cloud"]
        if any(k in text for k in ["quantum", "qubit", "physics"]):
            return CATEGORY_IMAGES["quantum"]
        if any(k in text for k in ["chip", "semiconductor", "nvidia", "intel", "hardware", "fab"]):
            return CATEGORY_IMAGES["hardware"]
        if any(k in text for k in ["code", "developer", "framework", "programming", "software", "github"]):
            return CATEGORY_IMAGES["dev"]
        return CATEGORY_IMAGES["default"]

    def _parse_date(self, date_str):
        """Parses ISO 8601 or RFC 2822 dates into UTC datetime."""
        if not date_str:
            return datetime.datetime.now(datetime.timezone.utc)
        try:
            cleaned = date_str.replace("Z", "+00:00")
            dt = datetime.datetime.fromisoformat(cleaned)
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=datetime.timezone.utc)
            return dt
        except Exception:
            pass
        try:
            dt_tuple = email.utils.parsedate_tz(date_str)
            if dt_tuple:
                timestamp = email.utils.mktime_tz(dt_tuple)
                return datetime.datetime.fromtimestamp(timestamp, datetime.timezone.utc)
        except Exception:
            pass
        return datetime.datetime.now(datetime.timezone.utc)

    def _clean_url(self, url):
        """Cleans and unescapes URLs."""
        if not url:
            return ""
        url = html.unescape(url).strip()
        url = url.replace("&#038;", "&").replace("&amp;", "&")
        return url

    def _clean_text(self, text):
        """Strips HTML entities, unicode escape tags, smart quotes, and normalizes whitespace."""
        if not text:
            return ""
        text = html.unescape(text)
        text = re.sub(r"<[^>]+>", "", text)
        
        # Replace unicode smart quotes, dashes, ellipses and windows-1252 artifacts
        replacements = {
            "\u2018": "'", "\u2019": "'", "\u201a": "'", "\u201b": "'",
            "\u201c": '"', "\u201d": '"', "\u201e": '"', "\u201f": '"',
            "\u2014": " - ", "\u2013": " - ", "\u2026": "...",
            "\xa0": " ", "\u200b": "", "\ufeff": "",
            "\ufffd": "'", "\x91": "'", "\x92": "'", "\x93": '"', "\x94": '"',
            "\x96": " - ", "\x97": " - ", "\x85": "...",
            "â€™": "'", "â€˜": "'", "â€œ": '"', "â€\x9d": '"', "â€": '"',
            "â€“": " - ", "â€”": " - ", "â€¦": "...",
            "&rsquo;": "'", "&lsquo;": "'", "&ldquo;": '"', "&rdquo;": '"',
            "&quot;": '"', "&#39;": "'", "&#8217;": "'", "&#8216;": "'",
            "&#8220;": '"', "&#8221;": '"', "&#8211;": " - ", "&#8212;": " - ",
            "&#8230;": "...", "&amp;": "&", "&lt;": "<", "&gt;": ">"
        }
        for old, new in replacements.items():
            text = text.replace(old, new)

        text = text.replace("\ufffd", "'")
        text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", text)
        text = re.sub(r"\s+", " ", text).strip()
        return text

    def _clean_title(self, title, source_name=""):
        """Cleans title and removes trailing source branding like ' - The Verge' or ' - Bloomberg.com'."""
        title = self._clean_text(title)
        known_publishers = [
            "TechCrunch", "The Verge", "Wired", "Ars Technica", "BBC News", "BBC",
            "Bloomberg", "Bloomberg.com", "Reuters", "CNBC", "ZDNET", "Engadget",
            "MIT Technology Review", "VentureBeat", "Forbes", "The Wall Street Journal", "WSJ"
        ]
        if source_name and source_name not in known_publishers:
            known_publishers.append(source_name)

        pub_pattern = "|".join(re.escape(p) for p in known_publishers)
        title = re.sub(rf"\s*[-|–—]\s*(?:{pub_pattern})\s*$", "", title, flags=re.I).strip()
        return title

    def _is_spam_or_promo(self, title, desc):
        text = f"{title.lower()} {desc.lower()}"
        return any(kw in text for kw in BLOG_OR_PROMO_KEYWORDS)

    def _calculate_relevance(self, title, desc, source, dt):
        """Calculates relevance score based on tech importance and real-time freshness."""
        score = 10
        text = f"{title.lower()} {desc.lower()}"

        for keyword, weight in TOPIC_SCORES.items():
            if keyword in text:
                score += weight

        # Freshness calculation based on current time
        now = datetime.datetime.now(datetime.timezone.utc)
        age_hours = (now - dt).total_seconds() / 3600.0
        if age_hours <= 2:
            score += 25
        elif age_hours <= 6:
            score += 20
        elif age_hours <= 12:
            score += 15
        elif age_hours <= 24:
            score += 10
        elif age_hours <= 48:
            score += 5
        else:
            score -= 10

        # Reputable tech source bonus
        reputable = ["techcrunch", "the verge", "wired", "ars technica", "bbc", "venturebeat", "reuters", "bloomberg"]
        if any(rep in source.lower() for rep in reputable):
            score += 8

        if len(title.split()) < 5:
            score -= 10

        return score

    def _generate_summaries(self, title, desc, source_name=""):
        """Generates a 20-30 word summary for modal and 30-40 word summary for PDF."""
        short_summary = self._build_deterministic_summary(title, desc, source_name=source_name, min_w=20, max_w=30, is_pdf=False)
        pdf_summary = self._build_deterministic_summary(title, desc, source_name=source_name, min_w=30, max_w=40, is_pdf=True)
        return short_summary, pdf_summary

    def _build_deterministic_summary(self, title, desc, source_name="", min_w=20, max_w=30, is_pdf=False):
        """Produces a strictly word-count bounded, natural-sounding professional summary."""
        cleaned_title = self._clean_title(title, source_name)
        cleaned_desc = self._clean_text(desc)
        cleaned_desc = re.sub(r"\[\+\d+\s+chars\]", "", cleaned_desc).strip()

        if cleaned_desc and not cleaned_desc.lower().startswith(cleaned_title[:20].lower()):
            base_content = f"{cleaned_title}. {cleaned_desc}"
        else:
            base_content = cleaned_title if cleaned_title else "Technology advancement announced"

        if is_pdf:
            educational_context = (
                "This major computing milestone provides valuable architectural insights for software engineers "
                "and university students tracking enterprise technologies across the global ecosystem."
            )
        else:
            educational_context = (
                "This significant technology update highlights rapid engineering innovation and offers "
                "practical insights for computer science students and software developers."
            )

        # Split base content into clean sentences
        sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", base_content) if s.strip()]
        combined = ""
        for s in sentences:
            candidate = f"{combined} {s}".strip() if combined else s
            w_count = len(candidate.split())
            if w_count <= max_w:
                combined = candidate
                if w_count >= min_w:
                    break
            else:
                if not combined:
                    words = s.split()
                    target_len = min(max_w - 2, max(min_w, (min_w + max_w) // 2))
                    chosen = words[:target_len]
                    while chosen and chosen[-1].lower().rstrip(".,;:-!?\"'") in HANGING_WORDS:
                        chosen.pop()
                    combined = " ".join(chosen).rstrip(",;:- ") + "."
                break

        # Supplement if below min_w
        w_count = len(combined.split())
        if w_count < min_w:
            ctx_words = educational_context.split()
            needed = max(min_w - w_count, (min_w + max_w) // 2 - w_count)
            supp = ctx_words[:needed]
            while supp and supp[-1].lower().rstrip(".,;:-!?\"'") in HANGING_WORDS:
                supp.pop()
            if supp:
                combined = f"{combined.rstrip('.')} - {' '.join(supp)}".rstrip(",;:- ") + "."

        # Clamp length within strict bounds
        words = combined.split()
        if len(words) > max_w:
            words = words[:max_w]
            while words and words[-1].lower().rstrip(".,;:-!?\"'") in HANGING_WORDS:
                words.pop()
            combined = " ".join(words).rstrip(",;:- ") + "."
        elif len(words) < min_w:
            padding = ["This", "development", "remains", "highly", "relevant", "for", "modern", "systems", "engineering."]
            while len(words) < min_w and padding:
                words.append(padding.pop(0))
            combined = " ".join(words).rstrip(",;:- ") + "."

        return combined

    def get_news_state(self):
        """Returns the current state for API consumers with auto self-heal."""
        now = datetime.datetime.now(datetime.timezone.utc)
        if (now >= self._next_update or (now - self._last_updated).total_seconds() >= REFRESH_INTERVAL_SECONDS) and not self._is_refreshing:
            try:
                threading.Thread(target=self.refresh_news, daemon=True, name="TechNewsAutoRefreshThread").start()
            except Exception as e:
                logger.warning("Failed to spawn background news refresh: %s", e)

        with self._lock:
            return {
                "success": True,
                "data": list(self._articles),
                "lastUpdated": self._last_updated.isoformat(),
                "nextUpdate": self._next_update.isoformat(),
                "refreshInterval": REFRESH_INTERVAL_SECONDS,
                "isRefreshing": self._is_refreshing,
                "hasError": bool(self._last_error),
                "errorMessage": self._last_error
            }


# Global singleton instance
news_service = TechNewsService()
