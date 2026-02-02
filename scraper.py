from typing import Optional
import sys
import signal
import logging
import time
import pandas as pd
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException


class Scraper:
    def __init__(self, headless=False):
        self.main_url = (
            "https://summerofcode.withgoogle.com/programs/2026/organizations"
        )
        self.data_list = []
        self.driver: Optional[webdriver.Chrome] = None
        self.logger = self.setup_logging()
        self.setup_signal_handler()
        self.initialize_driver(headless=headless)

    def setup_logging(self):
        logging.basicConfig(
            level=logging.INFO,
            format="%(asctime)s - %(levelname)s - %(message)s",
            filename="scraper.log",
            filemode="w",
        )
        return logging.getLogger(__name__)

    def setup_signal_handler(self):
        signal.signal(signal.SIGINT, self.signal_handler)

    def signal_handler(self, sig, frame):
        self.logger.warning("Interrupt received. Saving data and exiting...")
        self.save_data_to_csv()
        if self.driver:
            self.driver.quit()
        sys.exit(0)

    def initialize_driver(self, headless=False):
        try:
            options = webdriver.ChromeOptions()
            if headless:
                options.add_argument("--headless")
            self.driver = webdriver.Chrome(options=options)
            self.logger.info("Chrome driver initialized successfully.")
        except Exception as e:
            self.logger.error(f"Failed to initialize Chrome driver: {e}")
            sys.exit(1)

    def load_main_page(self):
        try:
            self.driver.get(self.main_url)
            self.logger.info(f"Navigated to {self.main_url}")
        except Exception as e:
            self.logger.error(f"Failed to load main page: {e}")
            self.driver.quit()
            sys.exit(1)

    def wait_for_org_links(self):
        try:
            WebDriverWait(self.driver, 20).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, "a.content"))
            )
            self.logger.info("Organization links loaded successfully.")
        except TimeoutException:
            self.logger.error("Timeout waiting for organization links to load.")
            self.driver.quit()
            sys.exit(1)

    def get_org_urls(self):
        try:
            org_links = self.driver.find_elements(By.CSS_SELECTOR, "a.content")
            org_urls = [
                link.get_attribute("href")
                for link in org_links
                if link.get_attribute("href")
            ]
            self.logger.info(f"Found {len(org_urls)} organizations on current page.")
            return org_urls
        except Exception as e:
            self.logger.error(f"Error finding organization links: {e}")
            self.driver.quit()
            sys.exit(1)

    def get_all_org_urls_automatic(self):
        """Automatically paginate through all pages and collect organization URLs."""
        all_org_urls = []
        page_number = 1

        self.logger.info("Starting automatic pagination...")

        while True:
            self.logger.info(f"Processing page {page_number}...")

            # Wait for organization links to load
            self.wait_for_org_links()

            # Get URLs from current page
            org_urls = self.get_org_urls()
            all_org_urls.extend(org_urls)

            self.logger.info(f"Captured {len(org_urls)} links from page {page_number}. Total so far: {len(all_org_urls)}")

            # Check if there's a "Next page" button and if it's enabled
            try:
                next_button = self.driver.find_element(
                    By.CSS_SELECTOR,
                    "button[aria-label='Next page']"
                )

                # Check if the next button is disabled
                is_disabled = next_button.get_attribute("disabled")

                if is_disabled:
                    self.logger.info("Reached the last page. No more pages to process.")
                    break

                # Click the next button
                next_button.click()
                self.logger.info("Navigating to next page...")

                # Wait a bit for the page to load
                time.sleep(2)
                page_number += 1

            except NoSuchElementException:
                self.logger.warning("Next page button not found. Stopping pagination.")
                break
            except Exception as e:
                self.logger.error(f"Error during pagination: {e}")
                break

        self.logger.info(f"Automatic pagination complete. Total URLs collected: {len(all_org_urls)}")
        return all_org_urls

    def getURLs(self, automatic=True):
        """
        Get organization URLs either automatically or manually.

        Args:
            automatic (bool): If True, automatically paginate through all pages.
                            If False, use manual pagination mode.
        """
        if automatic:
            return self.get_all_org_urls_automatic()

        # Manual pagination (original implementation)
        lazy_org_urls = []

        # TODO: Make this automatic
        print("Manual pagination, because I am lazy lol.")
        print("Navigate manually through the pages in the browser.")
        print("When a page is loaded, press Enter to capture the links from that page.")
        print("Type 'done' and press Enter when you are finished capturing pages.\n")
        while True:
            user_input = input(
                "Press Enter to capture links on the current page (or type 'done' to finish): "
            )
            if user_input.strip().lower() == "done":
                break
            self.wait_for_org_links()
            org_urls = self.get_org_urls()
            lazy_org_urls.extend(org_urls)
            print(f"Captured {len(org_urls)} links from this page.")
            print(
                "Now navigate manually (if needed) to the next page and then press Enter again.\n"
            )
        print(f"Total organization URLs collected: {len(lazy_org_urls)}")
        return lazy_org_urls

    def scrape_orgs(self, org_urls):
        """Extract organization names and URLs from the collected links."""
        for url in org_urls:
            self.logger.info(f"Processing organization: {url}")
            try:
                # Extract organization name from URL
                # URL format: https://summerofcode.withgoogle.com/programs/2026/organizations/org-name
                org_name = url.rstrip('/').split('/')[-1]
                # Convert URL slug to readable name (replace hyphens with spaces and title case)
                org_name_readable = org_name.replace('-', ' ').title()

                self.data_list.append(
                    {
                        "organization_name": org_name_readable,
                        "organization_slug": org_name,
                        "url": url,
                    }
                )
            except Exception as e:
                self.logger.error(f"Failed to process organization URL {url}: {e}")

    def save_data_to_csv(self):
        try:
            df = pd.DataFrame(self.data_list)
            df.to_csv("scraped_data.csv", index=False, encoding="utf-8")
            self.logger.info("Data saved to scraped_data.csv")
        except Exception as e:
            self.logger.error(f"Error saving to CSV: {e}")

    def close_driver(self):
        if self.driver:
            self.driver.quit()
            self.logger.info("Browser closed.")

    def run(self, automatic=True):
        """
        Run the scraper.

        Args:
            automatic (bool): If True, use automatic pagination. If False, use manual mode.
        """
        self.load_main_page()
        lazy_org_urls = self.getURLs(automatic=automatic)
        self.scrape_orgs(lazy_org_urls)
        self.save_data_to_csv()
        self.close_driver()
        self.logger.info("Scraping complete!")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(
        description="Scrape Google Summer of Code organizations"
    )
    parser.add_argument(
        "--manual",
        action="store_true",
        help="Use manual pagination mode instead of automatic",
    )
    parser.add_argument(
        "--headless",
        action="store_true",
        help="Run browser in headless mode",
    )

    args = parser.parse_args()

    scraper = Scraper(headless=args.headless)
    scraper.run(automatic=not args.manual)