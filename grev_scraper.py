import time
import logging
from bs4 import BeautifulSoup

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.common.exceptions import (
    NoSuchElementException,
    ElementClickInterceptedException,
    StaleElementReferenceException,
    WebDriverException
)

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")


# def make_driver(headless=False):
#     opts = Options()

#     if headless:
#         opts.add_argument("--headless=new")
#         opts.add_argument("--no-sandbox")
#         opts.add_argument("--disable-dev-shm-usage")

#     opts.add_argument("--disable-blink-features=AutomationControlled")
#     opts.add_argument(
#         "user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
#         "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36"
#     )

#     return webdriver.Chrome(options=opts)

import os
from selenium.webdriver.chrome.service import Service

def make_driver(headless=False):
    opts = Options()

    chrome_url = os.environ.get("CHROME_URL")

    if chrome_url:
        # Use remote Chrome container from Docker Compose
        if headless:
            opts.add_argument("--headless=new")
        opts.add_argument("--no-sandbox")
        opts.add_argument("--disable-dev-shm-usage")
        opts.add_argument("--window-size=1920,1080")
        
        import time
        driver = None
        for _ in range(10):
            try:
                driver = webdriver.Remote(
                    command_executor=chrome_url,
                    options=opts
                )
                driver.set_window_size(1920, 1080)
                break
            except Exception:
                print("Waiting for Chrome container to be ready...")
                time.sleep(1)
        
        if not driver:
            raise Exception("Failed to connect to Chrome container after 10 seconds.")
    else:
        # Fallback: connect to LOCAL chrome running on host machine via internal socat proxy
        opts.debugger_address = "127.0.0.1:9224"
        
        # Use explicitly downloaded chromedriver to bypass Selenium Manager hanging
        service = Service("/usr/local/bin/chromedriver")
        driver = webdriver.Chrome(service=service, options=opts)

    return driver


def scrape_google_reviews(restaurant_url, headless=False):
    """
    Scrapes ALL Google reviews from a restaurant page.

    Returns:
    [
        {
            "reviewer_name": "...",
            "rating": 5,
            "time": "3 months ago",
            "review_text": "..."
        }
    ]
    """

    driver = make_driver(headless=headless)

    reviews_data = []
    seen_review_ids = set()

    try:
        logging.info("Opening Google Maps page...")
        driver.get(restaurant_url)

        time.sleep(5)

        print(driver.title)

        time.sleep(10)

        

        # -----------------------------------
        # OPEN FULL REVIEWS PANEL
        # -----------------------------------

        logging.info("Opening full reviews panel...")

        from selenium.webdriver.support.ui import WebDriverWait
        from selenium.webdriver.support import expected_conditions as EC

        review_button = None

        try:
            # This is the ACTUAL reviews button on Google Maps
            review_button = WebDriverWait(driver, 20).until(
                EC.element_to_be_clickable((
                    By.CSS_SELECTOR,
                    'button[jsaction*="pane.reviewChart.moreReviews"]'
                ))
            )

        except Exception:
            pass

        # fallback
        if not review_button:
            try:
                buttons = driver.find_elements(By.CSS_SELECTOR, 'button[aria-label*="review"]')

                for btn in buttons:
                    aria = (btn.get_attribute("aria-label") or "").lower()

                    if "review" in aria:
                        review_button = btn
                        break

            except Exception:
                pass

        if not review_button:
            raise Exception("Could not find reviews button.")

        driver.execute_script("arguments[0].click();", review_button)

        logging.info("Clicked reviews button.")

        from selenium.webdriver.support.ui import WebDriverWait
        from selenium.webdriver.support import expected_conditions as EC

        time.sleep(5)

        logging.info("Waiting for reviews modal...")

        # Wait for ANY possible reviews container
        WebDriverWait(driver, 30).until(
            EC.presence_of_element_located((
                By.CSS_SELECTOR,
                'div.m6QErb, div[role="feed"]'
            ))
        )

        logging.info("Reviews modal appeared.")

        # Small hydration scroll
        driver.execute_script("""
        window.scrollBy(0, 500);
        """)

        time.sleep(3)

        # Find review cards FIRST
        review_cards = driver.find_elements(
            By.CSS_SELECTOR,
            'div.jftiEf, div[data-review-id]'
        )

        print("INITIAL REVIEW CARDS:", len(review_cards))

        if not review_cards:
            raise Exception("No review cards found.")

        # Find EXACT parent scroll container
        scrollable_div = driver.execute_script("""
        let card = arguments[0];

        while (card) {
            if (
                card.scrollHeight > card.clientHeight &&
                card.clientHeight > 300
            ) {
                return card;
            }

            card = card.parentElement;
        }

        return null;
        """, review_cards[0])

        if not scrollable_div:
            raise Exception("Could not locate reviews scroll container.")

        logging.info("Reviews scroll container found.")

        no_new_reviews_count = 0
        last_review_count = 0

        while True:

            print("=" * 80)
            print("SCROLL LOOP START")
            print("=" * 80)
            # ---------------------------------------
            # Expand all visible "More" buttons
            # ---------------------------------------
            try:
                more_buttons = driver.find_elements(By.XPATH, "//button[contains(., 'More')]")
                for btn in more_buttons:
                    try:
                        driver.execute_script("arguments[0].click();", btn)
                        time.sleep(0.1)
                    except Exception:
                        pass
            except Exception:
                pass

            # ---------------------------------------
            # Get visible review cards
            # ---------------------------------------
            review_cards = driver.find_elements(By.CSS_SELECTOR, 'div.jftiEf')

            logging.info(f"Visible review cards: {len(review_cards)}")
            if review_cards:
                print("FIRST CARD HTML:")
                print(review_cards[0].get_attribute("outerHTML")[:2000])

            for card in review_cards:

                try:
                    html = card.get_attribute("innerHTML")

                    soup = BeautifulSoup(html, "html.parser")

                    # -----------------------------
                    # Review ID
                    # -----------------------------
                    review_button = soup.select_one("button[data-review-id]")

                    review_id = None

                    if review_button:
                        review_id = review_button.get("data-review-id")

                    if not review_id:
                        continue

                    if review_id in seen_review_ids:
                        continue

                    seen_review_ids.add(review_id)

                    # -----------------------------
                    # Reviewer name
                    # -----------------------------
                    name_tag = soup.select_one(".d4r55")

                    reviewer_name = (
                        name_tag.get_text(strip=True)
                        if name_tag else None
                    )

                    # -----------------------------
                    # Rating
                    # -----------------------------
                    rating = None

                    rating_tag = soup.select_one('span[aria-label*="stars"]')

                    if rating_tag:
                        aria = rating_tag.get("aria-label", "")

                        try:
                            rating = int(aria.split(" ")[0])
                        except Exception:
                            rating = None

                    # -----------------------------
                    # Time
                    # -----------------------------
                    time_tag = soup.select_one(".rsqaWe")

                    review_time = (
                        time_tag.get_text(strip=True)
                        if time_tag else None
                    )

                    # -----------------------------
                    # Review text
                    # -----------------------------
                    text_tag = soup.select_one(".wiI7pd")

                    review_text = (
                        text_tag.get_text(" ", strip=True)
                        if text_tag else ""
                    )

                    reviews_data.append({
                        "reviewer_name": reviewer_name,
                        "rating": rating,
                        "time": review_time,
                        "review_text": review_text
                    })

                except Exception:
                    logging.exception("Failed parsing review card")
                    continue

            # ---------------------------------------
            # Scroll reviews container
            # ---------------------------------------
            driver.execute_script(
                """
                arguments[0].scrollTop = arguments[0].scrollHeight;
                """,
                scrollable_div
            )

            time.sleep(4)

            current_review_count = len(seen_review_ids)

            logging.info(f"Total unique reviews scraped: {current_review_count}")

            # ---------------------------------------
            # Stop condition
            # ---------------------------------------
            if current_review_count == last_review_count:
                no_new_reviews_count += 1
            else:
                no_new_reviews_count = 0

            last_review_count = current_review_count

            # stop after repeated no-growth
            if no_new_reviews_count >= 5:
                logging.info("No new reviews detected. Ending scrape.")
                break

        return reviews_data

    except WebDriverException:
        logging.exception("WebDriver crashed unexpectedly.")
        return []

    except Exception:
        logging.exception("Unexpected scraping error.")
        return []

    finally:
        try:
            driver.close()
        except Exception:
            pass

