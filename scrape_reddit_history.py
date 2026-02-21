#!/usr/bin/env python3
"""
Reddit History Scraper using Selenium.

Opens Reddit, waits for you to log in and solve any CAPTCHA,
then scrapes all your posts, comments, and other activity.
Saves results to reddit_history.json.

Usage:
    python scrape_reddit_history.py [--username USERNAME]

If no username is provided, it will be detected after login.
"""

import argparse
import json
import time
import sys
from datetime import datetime
from pathlib import Path

from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import (
    TimeoutException,
    NoSuchElementException,
    StaleElementReferenceException,
)

try:
    from webdriver_manager.chrome import ChromeDriverManager
except ImportError:
    ChromeDriverManager = None


def create_driver():
    """Create a Chrome WebDriver instance."""
    options = Options()
    # Don't run headless - user needs to interact
    options.add_argument("--start-maximized")
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    options.add_experimental_option("useAutomationExtension", False)

    if ChromeDriverManager:
        service = Service(ChromeDriverManager().install())
        driver = webdriver.Chrome(service=service, options=options)
    else:
        driver = webdriver.Chrome(options=options)

    # Make selenium less detectable
    driver.execute_script(
        "Object.defineProperty(navigator, 'webdriver', {get: () => undefined})"
    )
    return driver


def wait_for_login(driver, timeout=300):
    """Wait for user to log in. Returns the username."""
    print("\n" + "=" * 60)
    print("  Please log in to Reddit and solve any CAPTCHA.")
    print("  Waiting up to 5 minutes...")
    print("=" * 60 + "\n")

    driver.get("https://www.reddit.com/login/")
    time.sleep(2)

    start = time.time()
    while time.time() - start < timeout:
        # Check if we're logged in by looking for user menu or profile elements
        try:
            # New Reddit: check for user dropdown
            cookies = driver.get_cookies()
            for cookie in cookies:
                if cookie["name"] == "reddit_session":
                    print("[+] Login detected via session cookie!")
                    time.sleep(2)
                    # Try to get username
                    return detect_username(driver)
            # Also check URL - if redirected away from login
            if "/login" not in driver.current_url and "reddit.com" in driver.current_url:
                # Might be logged in, verify
                for cookie in driver.get_cookies():
                    if cookie["name"] in ("reddit_session", "token_v2"):
                        print("[+] Login detected!")
                        time.sleep(2)
                        return detect_username(driver)
        except Exception:
            pass
        time.sleep(2)

    raise TimeoutException("Login timed out after 5 minutes")


def detect_username(driver):
    """Try to detect the logged-in username."""
    try:
        # Navigate to profile to get username
        driver.get("https://www.reddit.com/user/me/")
        time.sleep(3)
        url = driver.current_url
        # URL should redirect to /user/<username>/
        if "/user/" in url and "/user/me" not in url:
            username = url.split("/user/")[1].strip("/").split("/")[0]
            print(f"[+] Detected username: {username}")
            return username
    except Exception:
        pass
    return None


def scrape_json_page(driver, url, max_retries=3):
    """Fetch a Reddit .json page and return parsed data."""
    for attempt in range(max_retries):
        try:
            driver.get(url)
            time.sleep(2)

            # Reddit JSON pages render as plain text in <pre> tag
            body = driver.find_element(By.TAG_NAME, "body").text
            # Sometimes Reddit wraps JSON in a <pre> tag
            try:
                pre = driver.find_element(By.TAG_NAME, "pre").text
                body = pre
            except NoSuchElementException:
                pass

            data = json.loads(body)
            return data
        except json.JSONDecodeError:
            print(f"  [!] JSON parse error on attempt {attempt + 1}, retrying...")
            time.sleep(3)
        except Exception as e:
            print(f"  [!] Error on attempt {attempt + 1}: {e}")
            time.sleep(3)
    return None


def scrape_listing(driver, base_url, label="items"):
    """Scrape a paginated Reddit listing (posts, comments, etc.)."""
    items = []
    after = None
    page = 0

    while True:
        page += 1
        url = f"{base_url}.json?limit=100&raw_json=1"
        if after:
            url += f"&after={after}"

        print(f"  Fetching {label} page {page} (collected {len(items)} so far)...")
        data = scrape_json_page(driver, url)

        if not data:
            print(f"  [!] Failed to fetch page, stopping.")
            break

        children = data.get("data", {}).get("children", [])
        if not children:
            break

        for child in children:
            item = child.get("data", {})
            items.append(item)

        after = data.get("data", {}).get("after")
        if not after:
            break

        # Rate limit
        time.sleep(1.5)

    print(f"  [+] Collected {len(items)} {label}")
    return items


def format_post(post):
    """Extract relevant fields from a post."""
    created = post.get("created_utc", 0)
    return {
        "type": "post",
        "id": post.get("name"),
        "subreddit": post.get("subreddit"),
        "title": post.get("title"),
        "selftext": post.get("selftext", ""),
        "url": post.get("url"),
        "score": post.get("score", 0),
        "ups": post.get("ups", 0),
        "downs": post.get("downs", 0),
        "upvote_ratio": post.get("upvote_ratio"),
        "num_comments": post.get("num_comments", 0),
        "view_count": post.get("view_count"),
        "created_utc": created,
        "created_date": datetime.utcfromtimestamp(created).isoformat() if created else None,
        "permalink": post.get("permalink"),
        "is_self": post.get("is_self"),
        "link_flair_text": post.get("link_flair_text"),
        "over_18": post.get("over_18"),
        "distinguished": post.get("distinguished"),
        "removed_by_category": post.get("removed_by_category"),
    }


def format_comment(comment):
    """Extract relevant fields from a comment."""
    created = comment.get("created_utc", 0)
    return {
        "type": "comment",
        "id": comment.get("name"),
        "subreddit": comment.get("subreddit"),
        "body": comment.get("body", ""),
        "body_html": comment.get("body_html", ""),
        "score": comment.get("score", 0),
        "ups": comment.get("ups", 0),
        "downs": comment.get("downs", 0),
        "created_utc": created,
        "created_date": datetime.utcfromtimestamp(created).isoformat() if created else None,
        "permalink": comment.get("permalink"),
        "link_title": comment.get("link_title"),
        "link_url": comment.get("link_url"),
        "link_id": comment.get("link_id"),
        "parent_id": comment.get("parent_id"),
        "distinguished": comment.get("distinguished"),
        "controversiality": comment.get("controversiality"),
    }


def scrape_overview(driver, username):
    """Scrape the overview (mixed posts + comments, sorted by new)."""
    base_url = f"https://www.reddit.com/user/{username}/overview"
    raw_items = scrape_listing(driver, base_url, label="overview items")

    items = []
    for item in raw_items:
        kind = item.get("name", "")
        if kind.startswith("t3_") or "title" in item:
            items.append(format_post(item))
        elif kind.startswith("t1_") or "body" in item:
            items.append(format_comment(item))
        else:
            items.append({"type": "unknown", "raw": item})
    return items


def fetch_post_view_counts(driver, posts):
    """Visit each post individually to get view counts (only visible to the author)."""
    total = len(posts)
    updated = 0
    for i, post in enumerate(posts):
        permalink = post.get("permalink")
        if not permalink:
            continue
        print(f"  Fetching view count for post {i + 1}/{total}: {post.get('title', '')[:50]}...")
        url = f"https://www.reddit.com{permalink}.json?raw_json=1"
        data = scrape_json_page(driver, url)
        if data and isinstance(data, list) and len(data) > 0:
            post_data = data[0].get("data", {}).get("children", [{}])[0].get("data", {})
            view_count = post_data.get("view_count")
            if view_count is not None:
                post["view_count"] = view_count
                updated += 1
                print(f"    -> {view_count:,} views")
            else:
                print(f"    -> view count not available")
        time.sleep(1.5)
    print(f"  [+] Updated view counts for {updated}/{total} posts")
    return posts


def scrape_posts(driver, username):
    """Scrape all submitted posts."""
    base_url = f"https://www.reddit.com/user/{username}/submitted"
    raw_items = scrape_listing(driver, base_url, label="posts")
    return [format_post(p) for p in raw_items]


def scrape_comments(driver, username):
    """Scrape all comments."""
    base_url = f"https://www.reddit.com/user/{username}/comments"
    raw_items = scrape_listing(driver, base_url, label="comments")
    return [format_comment(c) for c in raw_items]


def scrape_saved(driver, username):
    """Scrape saved items (only visible if logged in as that user)."""
    base_url = f"https://www.reddit.com/user/{username}/saved"
    raw_items = scrape_listing(driver, base_url, label="saved items")

    items = []
    for item in raw_items:
        kind = item.get("name", "")
        if kind.startswith("t3_") or "title" in item:
            items.append(format_post(item))
        elif kind.startswith("t1_") or "body" in item:
            items.append(format_comment(item))
        else:
            items.append({"type": "unknown", "raw": item})
    return items


def scrape_upvoted(driver, username):
    """Scrape upvoted items (only visible if logged in as that user)."""
    base_url = f"https://www.reddit.com/user/{username}/upvoted"
    raw_items = scrape_listing(driver, base_url, label="upvoted items")

    items = []
    for item in raw_items:
        kind = item.get("name", "")
        if kind.startswith("t3_") or "title" in item:
            items.append(format_post(item))
        elif kind.startswith("t1_") or "body" in item:
            items.append(format_comment(item))
        else:
            items.append({"type": "unknown", "raw": item})
    return items


def scrape_gilded(driver, username):
    """Scrape gilded (awarded) items."""
    base_url = f"https://www.reddit.com/user/{username}/gilded"
    raw_items = scrape_listing(driver, base_url, label="gilded items")

    items = []
    for item in raw_items:
        kind = item.get("name", "")
        if kind.startswith("t3_") or "title" in item:
            items.append(format_post(item))
        elif kind.startswith("t1_") or "body" in item:
            items.append(format_comment(item))
        else:
            items.append({"type": "unknown", "raw": item})
    return items


def main():
    parser = argparse.ArgumentParser(description="Scrape Reddit user history")
    parser.add_argument("--username", "-u", help="Reddit username (auto-detected if not provided)")
    parser.add_argument("--output", "-o", default="reddit_history.json", help="Output file (default: reddit_history.json)")
    parser.add_argument("--skip-saved", action="store_true", help="Skip scraping saved items")
    parser.add_argument("--skip-upvoted", action="store_true", help="Skip scraping upvoted items")
    args = parser.parse_args()

    print("[*] Starting Reddit History Scraper")
    print("[*] Creating browser instance...")

    driver = create_driver()

    try:
        # Step 1: Wait for login
        detected_username = wait_for_login(driver)
        username = args.username or detected_username

        if not username:
            username = input("Could not detect username. Please enter it: ").strip()

        print(f"\n[*] Scraping history for u/{username}")
        print("=" * 60)

        history = {
            "username": username,
            "scraped_at": datetime.utcnow().isoformat(),
            "posts": [],
            "comments": [],
            "saved": [],
            "upvoted": [],
            "gilded": [],
        }

        # Step 2: Scrape posts
        print("\n[1/6] Scraping posts...")
        history["posts"] = scrape_posts(driver, username)

        # Step 3: Fetch view counts for each post
        if history["posts"]:
            print("\n[2/6] Fetching view counts for each post...")
            history["posts"] = fetch_post_view_counts(driver, history["posts"])

        # Step 4: Scrape comments
        print("\n[3/6] Scraping comments...")
        history["comments"] = scrape_comments(driver, username)

        # Step 5: Scrape saved (private)
        if not args.skip_saved:
            print("\n[4/6] Scraping saved items (private - may be empty if not your account)...")
            history["saved"] = scrape_saved(driver, username)
        else:
            print("\n[4/6] Skipping saved items")

        # Step 6: Scrape upvoted (private)
        if not args.skip_upvoted:
            print("\n[5/6] Scraping upvoted items (private - may be empty if not your account)...")
            history["upvoted"] = scrape_upvoted(driver, username)
        else:
            print("\n[5/6] Skipping upvoted items")

        # Step 7: Scrape gilded
        print("\n[6/6] Scraping gilded items...")
        history["gilded"] = scrape_gilded(driver, username)

        # Summary
        print("\n" + "=" * 60)
        print("  SCRAPE COMPLETE")
        print("=" * 60)
        print(f"  Posts:    {len(history['posts'])}")
        print(f"  Comments: {len(history['comments'])}")
        print(f"  Saved:    {len(history['saved'])}")
        print(f"  Upvoted:  {len(history['upvoted'])}")
        print(f"  Gilded:   {len(history['gilded'])}")

        # Save
        output_path = Path(args.output)
        with open(output_path, "w") as f:
            json.dump(history, f, indent=2, ensure_ascii=False)
        print(f"\n[+] Saved to {output_path.resolve()}")
        print(f"    File size: {output_path.stat().st_size / 1024:.1f} KB")

    finally:
        print("\n[*] Closing browser...")
        driver.quit()


if __name__ == "__main__":
    main()
