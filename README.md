# Google Maps Reviews Scraper

A robust, containerized Python web scraper designed to extract reviews from Google Maps. It uses Selenium for browser automation to navigate Google's dynamic DOM and BeautifulSoup4 (BS4) for fast and efficient data extraction.

## 🐳 Docker Setup & Architecture

This project is fully containerized using Docker Compose to ensure a consistent and headless browser environment. It uses a multi-container architecture.

### The Chrome Container
We do not use a locally installed Chrome browser. Instead, we use the official `selenium/standalone-chrome:latest` image.
- **Why?** It isolates the browser environment, preventing driver mismatch errors and making it OS-independent.
- **Shared Memory (`shm_size: 2g`)**: Google Maps is heavily JavaScript-dependent. We allocate 2GB of shared memory to prevent the Chrome container from crashing during intensive DOM manipulation.
- **noVNC Integration**: The container comes with a built-in VNC server accessible via a web browser. This allows you to visually debug the "headless" scraping process in real-time.

### Port Mappings
- **Port `4444:4444`**: This is the WebDriver port. The Python scraper container sends Selenium commands to Chrome through this port (using the `CHROME_URL` environment variable).
- **Port `7900:7900`**: This is the noVNC port. You can open `http://localhost:7900` (Password: `secret`) in your local browser to watch the scraping happen live.

### Network Configuration
Both the Chrome container (`scraper_chrome`) and the Python container (`scraper_app`) are placed on a shared Docker bridge network (`scraper_network`). This allows the Python script to communicate with Chrome using the hostname `http://chrome:4444/wd/hub`.

### Running the Project
To start the scraping process, simply run:
```bash
docker compose up --build
```
*(To watch it live, open `http://localhost:7900` in your browser as soon as the containers start).*

---

## ⚙️ How the Scraper Works (Step-by-Step)

The core logic resides in `grev_scraper.py`. Here is a comprehensive explanation of how it navigates Google Maps:

1. **Initialization & Connecting to Chrome**: The script checks for the `CHROME_URL` environment variable. If found, it connects to the remote Docker Chrome container. It configures the browser to bypass bot detection (`--no-sandbox`, `--disable-dev-shm-usage`) and sets the window size to `1920x1080`.
2. **Double-Load Strategy**: Google Maps URLs can be notoriously finicky. The script calls `driver.get(url)` twice, with `time.sleep(10)` pauses in between, to guarantee the page is fully loaded and stabilized.
3. **Forcing Hydration**: It injects a Javascript command (`window.scrollTo(0, document.body.scrollHeight)`) to scroll the entire window. This forces Google Maps' React/Angular framework to "hydrate" (load) the dynamic elements in the DOM.
4. **Locating the Feed**: It searches the page for all `div` elements with the attribute `role="feed"` using XPath (`//div[@role="feed"]`). Because Google Maps uses multiple feeds, the script selects the *last* feed found (`feeds[-1]`), which is universally the reviews container.
5. **Priming the Reviews**: Before scraping starts, the script manually scrolls the reviews feed to the bottom 3 times. This forces the browser to fetch the first batch of AJAX review data from Google's servers.
6. **The Infinite Scraping Loop**:
   - **Clicking "More"**: It searches for all "More" buttons (`button.w8nwRe`) on truncated reviews and clicks them via Javascript to expand the full text.
   - **Extracting HTML**: It grabs the raw HTML of all visible review cards (`div.jftiEf`) and passes them to BeautifulSoup for processing (which is much faster than using Selenium for data extraction).
   - **Scrolling Down**: It uses Javascript to scroll the container down by `3000` pixels (`scrollBy(0, 3000)`) to trigger the next AJAX load.
   - **Stop Condition**: It tracks the total number of unique reviews found. If the count does not increase for 5 consecutive loops (meaning we hit the bottom), the scraper safely exits and returns the data.

---

## 📊 Data Extraction (BeautifulSoup4)

Selenium is only used for navigation. To extract the actual text, the script feeds the raw HTML of each review card to BeautifulSoup4.

BS4 parses the card and looks for specific CSS selectors:
- **Review ID**: Extracted from the `data-review-id` attribute on the inner button. This ensures we don't count duplicate reviews when scrolling.
- **Reviewer Name**: Extracted from the `.d4r55` class.
- **Rating**: Google stores the rating inside an `aria-label` (e.g., `"5 stars"`). The script extracts this label and splits the string to get the integer rating.
- **Time/Date**: Extracted from the `.rsqaWe` class (e.g., "3 months ago").
- **Review Text**: Extracted from the `.wiI7pd` class.

---

## 🛠️ Maintaining the Scraper (Handling DOM Changes)

Google frequently updates its DOM structure. If the scraper suddenly stops finding data, Google likely changed the CSS class names (which are obfuscated/randomized).

### How to Fix Broken Selectors
1. Open the target Google Maps URL in your normal Chrome browser.
2. Right-click on the element that is failing (e.g., the review card, the reviewer's name, or the text) and click **Inspect**.
3. Look at the `class="..."` of that element or its parent.
4. Update the corresponding selector in `grev_scraper.py`:

**Where to update in code:**
- **The Main Review Card**: Update `div.jftiEf` in `driver.find_elements(By.CSS_SELECTOR, 'div.jftiEf')`.
- **The "More" Button**: Update `button.w8nwRe` in the expand logic.
- **The Reviewer Name**: Update `.d4r55` in the BS4 `soup.select_one(".d4r55")`.
- **The Review Text**: Update `.wiI7pd` in the BS4 `soup.select_one(".wiI7pd")`.
- **The Time**: Update `.rsqaWe` in the BS4 `soup.select_one(".rsqaWe")`.

### Known Limitations
- **Google A/B Testing**: Google occasionally serves completely different UI layouts to different users (A/B testing). If the scraper fails, check noVNC (`http://localhost:7900`) to see if the UI looks vastly different.
- **Rate Limiting**: Scraping thousands of reviews too quickly may trigger a CAPTCHA or temporarily block the container's IP. If reviews refuse to load when scrolling in noVNC, you have likely been rate-limited.
- **Translation Banners**: Sometimes Google injects "Translated by Google" banners which can slightly alter the structure of the review text div. BS4's `get_text(strip=True)` generally handles this safely.
