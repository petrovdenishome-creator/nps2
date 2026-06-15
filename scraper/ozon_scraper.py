"""
Ozon review scraper using Playwright.
Run locally (not in cloud) — Ozon blocks datacenter IPs.

Usage:
    pip install -r requirements.txt
    playwright install chromium
    python ozon_scraper.py
"""

import asyncio
import json
import logging
import os
import random
import sys
from datetime import datetime
from pathlib import Path

import httpx
from dotenv import load_dotenv
from playwright.async_api import async_playwright

load_dotenv(Path(__file__).parent.parent / ".env")

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)

BACKEND_URL = os.getenv("BACKEND_URL", "http://localhost:8000")
OZON_CLIENT_ID = os.getenv("OZON_CLIENT_ID", "")
OZON_API_KEY = os.getenv("OZON_API_KEY", "")


async def fetch_products_from_api() -> list[dict]:
    """Fetch product list from Ozon Seller API."""
    headers = {
        "Client-Id": OZON_CLIENT_ID,
        "Api-Key": OZON_API_KEY,
        "Content-Type": "application/json",
    }
    products = []
    last_id = ""
    async with httpx.AsyncClient(timeout=30) as client:
        while True:
            r = await client.post(
                "https://api-seller.ozon.ru/v3/product/list",
                json={"filter": {"visibility": "ALL"}, "last_id": last_id, "limit": 100},
                headers=headers,
            )
            r.raise_for_status()
            data = r.json()
            items = data.get("result", {}).get("items", [])
            if not items:
                break
            products.extend(items)
            last_id = data.get("result", {}).get("last_id", "")
            if not last_id:
                break
            await asyncio.sleep(0.5)
    return products


async def get_ozon_product_url(page, product_id: int) -> str | None:
    """Resolve product SKU to ozon.ru URL."""
    headers = {
        "Client-Id": OZON_CLIENT_ID,
        "Api-Key": OZON_API_KEY,
        "Content-Type": "application/json",
    }
    async with httpx.AsyncClient(timeout=15) as client:
        # Try to get product URL from seller API
        r = await client.post(
            "https://api-seller.ozon.ru/v1/product/info/stocks",
            json={"filter": {"product_id": [product_id], "visibility": "ALL"}, "last_id": "", "limit": 1},
            headers=headers,
        )
        if r.status_code == 200:
            items = r.json().get("result", {}).get("items", [])
            if items:
                sku = items[0].get("sku") or product_id
                return f"https://www.ozon.ru/product/{sku}/"
    return f"https://www.ozon.ru/product/{product_id}/"


async def scrape_reviews_for_product(
    page, product_id: int, max_pages: int = 10
) -> list[dict]:
    """Scrape reviews from public Ozon product reviews page."""
    reviews = []

    # Navigate to reviews tab
    url = f"https://www.ozon.ru/product/{product_id}/reviews/"
    logger.info(f"Scraping {url}")

    try:
        await page.goto(url, wait_until="domcontentloaded", timeout=30000)
        await asyncio.sleep(random.uniform(2, 4))

        # Check if page loaded (not blocked)
        title = await page.title()
        if "ozon" not in title.lower() and "озон" not in title.lower():
            logger.warning(f"Possible block detected for product {product_id}, title: {title}")
            return reviews

        for page_num in range(1, max_pages + 1):
            logger.info(f"  Page {page_num}")

            # Wait for reviews to load
            try:
                await page.wait_for_selector('[data-widget="webReviewAuthor"], .k8t', timeout=8000)
            except Exception:
                logger.info(f"  No reviews found on page {page_num}")
                break

            # Extract reviews via JavaScript
            page_reviews = await page.evaluate("""
                () => {
                    const reviews = [];

                    // Find review containers - try multiple selectors
                    const containers = document.querySelectorAll('[data-index]') ||
                                       document.querySelectorAll('.yz8');

                    document.querySelectorAll('*').forEach(el => {
                        const text = el.getAttribute('data-widget');
                        if (text === 'webReview' || text === 'webSingleReview') {
                            // Find rating within this review
                            const stars = el.querySelectorAll('svg[style*="fill"]');
                            let rating = 0;
                            // Try to find rating from aria-label or star elements
                            const ratingEl = el.querySelector('[aria-label*="звезд"], [class*="stars"]');
                            if (ratingEl) {
                                const label = ratingEl.getAttribute('aria-label') || '';
                                const match = label.match(/(\d)/);
                                if (match) rating = parseInt(match[1]);
                            }

                            // Get star count from filled star elements
                            if (!rating) {
                                const allStars = el.querySelectorAll('svg');
                                let filled = 0;
                                allStars.forEach(svg => {
                                    const style = svg.getAttribute('style') || '';
                                    const cls = svg.getAttribute('class') || '';
                                    if (style.includes('color: var(--ozYellow)') ||
                                        cls.includes('active') ||
                                        style.includes('#FFD700') ||
                                        style.includes('rgb(255')) {
                                        filled++;
                                    }
                                });
                                if (filled > 0 && filled <= 5) rating = filled;
                            }

                            // Get text
                            const textEls = el.querySelectorAll('[itemprop="reviewBody"], [class*="text"], p');
                            let text = '';
                            textEls.forEach(t => {
                                if (t.textContent.length > text.length) text = t.textContent.trim();
                            });

                            // Get author
                            const authorEl = el.querySelector('[itemprop="author"], [class*="author"]');
                            const author = authorEl ? authorEl.textContent.trim() : '';

                            // Get date
                            const dateEl = el.querySelector('[datetime], time');
                            const date = dateEl ? (dateEl.getAttribute('datetime') || dateEl.textContent.trim()) : '';

                            if (rating > 0 || text) {
                                reviews.push({ rating, text: text.slice(0, 2000), author, date });
                            }
                        }
                    });

                    return reviews;
                }
            """)

            if page_reviews:
                logger.info(f"  Found {len(page_reviews)} reviews on page {page_num}")
                reviews.extend(page_reviews)
            else:
                # Try alternative extraction via JSON-LD
                json_ld = await page.evaluate("""
                    () => {
                        const scripts = document.querySelectorAll('script[type="application/ld+json"]');
                        const results = [];
                        scripts.forEach(s => {
                            try {
                                const d = JSON.parse(s.textContent);
                                if (d['@type'] === 'Product' && d.review) {
                                    d.review.forEach(r => {
                                        results.push({
                                            rating: r.reviewRating?.ratingValue || 0,
                                            text: r.reviewBody || '',
                                            author: r.author?.name || '',
                                            date: r.datePublished || '',
                                        });
                                    });
                                }
                            } catch(e) {}
                        });
                        return results;
                    }
                """)
                if json_ld:
                    logger.info(f"  Found {len(json_ld)} reviews via JSON-LD on page {page_num}")
                    reviews.extend(json_ld)
                else:
                    logger.info(f"  No reviews extracted on page {page_num}, stopping")
                    break

            # Go to next page
            next_btn = await page.query_selector('a[aria-label="Следующая страница"], button:has-text("Следующая")')
            if not next_btn:
                logger.info(f"  No next page button, done with product {product_id}")
                break

            await next_btn.click()
            await asyncio.sleep(random.uniform(2, 3))

    except Exception as e:
        logger.error(f"Error scraping product {product_id}: {e}")

    return reviews


async def push_reviews_to_backend(product_ozon_id: str, product_name: str, reviews: list[dict]):
    """Send scraped reviews to the backend API."""
    async with httpx.AsyncClient(timeout=30) as client:
        # Ensure product exists
        r = await client.post(
            f"{BACKEND_URL}/api/scraper/ingest",
            json={
                "ozon_product_id": product_ozon_id,
                "product_name": product_name,
                "reviews": reviews,
            },
        )
        if r.status_code == 200:
            result = r.json()
            logger.info(f"Ingested: {result}")
        else:
            logger.error(f"Failed to ingest: {r.status_code} {r.text}")


async def main():
    logger.info("Starting Ozon review scraper")
    logger.info(f"Backend: {BACKEND_URL}")

    # Fetch products from Seller API
    logger.info("Fetching products from Ozon Seller API...")
    products = await fetch_products_from_api()
    logger.info(f"Found {len(products)} products")

    if not products:
        logger.error("No products found. Check OZON_CLIENT_ID and OZON_API_KEY in .env")
        sys.exit(1)

    async with async_playwright() as pw:
        browser = await pw.chromium.launch(
            headless=True,
            args=[
                "--no-sandbox",
                "--disable-blink-features=AutomationControlled",
                "--disable-dev-shm-usage",
            ],
        )
        context = await browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
            viewport={"width": 1280, "height": 800},
            locale="ru-RU",
            timezone_id="Europe/Moscow",
        )
        # Mask automation
        await context.add_init_script("""
            Object.defineProperty(navigator, 'webdriver', { get: () => undefined });
            Object.defineProperty(navigator, 'plugins', { get: () => [1, 2, 3] });
        """)

        page = await context.new_page()

        for product in products:
            product_id = product["product_id"]
            offer_id = product.get("offer_id", str(product_id))

            reviews = await scrape_reviews_for_product(page, product_id, max_pages=5)

            if reviews:
                # Filter valid reviews
                valid = [r for r in reviews if 1 <= r.get("rating", 0) <= 5]
                logger.info(f"Product {product_id}: {len(valid)} valid reviews scraped")
                if valid:
                    await push_reviews_to_backend(
                        product_ozon_id=str(product_id),
                        product_name=offer_id,
                        reviews=valid,
                    )
            else:
                logger.info(f"Product {product_id}: no reviews found")

            # Polite delay between products
            await asyncio.sleep(random.uniform(3, 6))

        await browser.close()

    logger.info("Scraping complete!")


if __name__ == "__main__":
    asyncio.run(main())
