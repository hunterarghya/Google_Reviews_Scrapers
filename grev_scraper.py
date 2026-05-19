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

        print(driver.page_source[:5000])

        time.sleep(10)

        driver.get(restaurant_url)

        time.sleep(10)

        # -----------------------------------
        # FORCE GOOGLE MAPS HYDRATION
        # -----------------------------------
        driver.execute_script("""
        window.scrollTo(0, document.body.scrollHeight);
        """)

        time.sleep(3)

        # -----------------------------------
        # DEBUG TOTAL DIV COUNT
        # -----------------------------------
        all_divs = driver.find_elements(By.TAG_NAME, "div")

        print("TOTAL DIVS:", len(all_divs))

        print("CURRENT URL:", driver.current_url)

        logging.info("Finding reviews feed...")

        print("CURRENT URL:", driver.current_url)

        logging.info("Finding reviews feed...")

        # feeds = driver.find_elements(By.CSS_SELECTOR, 'div[role="feed"]')
        feeds = driver.find_elements(By.XPATH, '//div[@role="feed"]')


        print("TOTAL FEEDS FOUND:", len(feeds))

        if not feeds:
            raise Exception("No feeds found.")

        # reviews feed is usually the last one
        scrollable_div = feeds[-1]

        logging.info("Reviews feed found.")

        # IMPORTANT:
        # Force Google to mount review cards first
        logging.info("Priming reviews by scrolling...")

        for _ in range(3):
            driver.execute_script(
                "arguments[0].scrollTop = arguments[0].scrollHeight",
                scrollable_div
            )

            time.sleep(2)

        # # -----------------------------
        # # Wait for reviews to load
        # # -----------------------------
        # logging.info("Waiting for review cards to load...")
        # from selenium.webdriver.support.ui import WebDriverWait
        # from selenium.webdriver.support import expected_conditions as EC

        # review_cards = []
        # try:
        #     # Wait up to 15 seconds for at least one review card to appear
        #     WebDriverWait(driver, 15).until(
        #         EC.presence_of_element_located((By.CSS_SELECTOR, 'div.jJc9Ad, div.jftiEf'))
        #     )
        # except Exception:
        #     logging.warning("No review cards appeared after 15 seconds. Saving debug HTML.")
        #     with open('debug_page.html', 'w', encoding='utf-8') as f:
        #         f.write(driver.page_source)

        # # -----------------------------
        # # Find reviews scroll container
        # # -----------------------------
        # logging.info("Finding reviews container via first review card...")
        # scrollable_div = None

        # try:
        #     first_card = driver.find_element(By.CSS_SELECTOR, 'div.jJc9Ad, div.jftiEf')
        #     # 100% foolproof way to find the EXACT container that holds the reviews
        #     scrollable_div = driver.execute_script("return arguments[0].closest('.m6QErb');", first_card)
        #     if scrollable_div:
        #         logging.info("Reviews container successfully found!")
        # except Exception:
        #     pass

        # if not scrollable_div:
        #     logging.warning("Could not find the scrollable reviews container! Attempting fallback...")
        #     try:
        #         scrollable_div = driver.find_element(By.CSS_SELECTOR, 'div.m6QErb.DxyBCb, div.m6QErb.XiKgde')
        #     except Exception:
        #         raise NoSuchElementException("Failed to find any scrollable container.")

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
                more_buttons = driver.find_elements(By.CSS_SELECTOR, 'button.w8nwRe')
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
                arguments[0].scrollBy(0, 3000);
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


# Example usage
# if __name__ == "__main__":

#     url = "http://google.com/maps/search/pink+adrak/@28.415457,76.7343948,11z?entry=ttu&g_ep=EgoyMDI2MDUxMy4wIKXMDSoASAFQAw%3D%3D"

#     reviews = scrape_google_reviews(url)

#     print(f"\nScraped {len(reviews)} reviews.\n")

#     for r in reviews[:5]:
#         print(r)
#         print("-" * 80)