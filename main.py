import json
import os
import smtplib
import ssl
import time
from email.message import EmailMessage

from dotenv import load_dotenv
from vinted_scraper import VintedScraper


def notifyEmail(title: str, message: str):

    msg = EmailMessage()

    msg["From"] = os.getenv("SMTP_ACCOUNT")
    msg["To"] = os.getenv("NOTIFICATION_EMAIL_TO")
    msg["Subject"] = title

    msg.set_content(message)

    context = ssl.create_default_context()

    smtpServer = os.getenv("SMTP_SERVER", "")
    smtpPort = int(os.getenv("SMTP_PORT", ""))
    smtpPassword = os.getenv("SMTP_PASSWORD", "")

    with smtplib.SMTP_SSL(smtpServer, smtpPort, context=context) as server:
        server.login(msg["From"], smtpPassword)
        server.send_message(msg)


def fuzzyMatching(a: str, b: str) -> float:

    a = a.lower()
    b = b.lower()

    if a == b:
        return 100

    matrix = []
    for i in range(len(a) + 1):
        row = []
        for j in range(len(b) + 1):
            if i == 0:
                row.append(j)
                continue
            if j == 0:
                row.append(i)
                continue
            row.append(
                min(row[j - 1], matrix[i - 1][j], matrix[i - 1][j - 1]) + 1
                if a[i - 1] != b[j - 1]
                else matrix[i - 1][j - 1]
            )
        matrix.append(row)
    dst = matrix[len(a)][len(b)]

    # normalize levenshtein
    return (1 - (dst / max(len(a), len(b)))) * 100


def isTitleInWishlist(title: str, price: float, wishlist: dict):

    titleWords = title.split()
    titleWordsCount = len(titleWords)

    for game in wishlist.values():
        aliases = game["aliases"]
        maxPrice = game["maxPrice"]

        if price > maxPrice:
            continue

        for alias in aliases:
            windowSize = len(alias.split())
            for i in range(titleWordsCount - (windowSize - 1)):
                scanTitle = " ".join(titleWords[i : i + windowSize])
                tmp = fuzzyMatching(alias, scanTitle)
                if tmp > 70:
                    return True
    return False


def main():

    if not load_dotenv():
        print("Env file does not exist")
        return 1

    # required
    SMTP_ACCOUNT = os.getenv("SMTP_ACCOUNT")
    SMTP_PORT = os.getenv("SMTP_PORT")
    SMTP_PASSWORD = os.getenv("SMTP_PASSWORD")
    SMTP_SERVER = os.getenv("SMTP_SERVER")
    NOTIFICATION_EMAIL_TO = os.getenv("NOTIFICATION_EMAIL_TO")

    # optional
    VINTED_URL = os.getenv("VINTED_URL") or "https://www.vinted.com"
    SEARCH_CATEGORY_ID = os.getenv("SEARCH_CATEGORY_ID", "")  # id as str

    if (
        not SMTP_ACCOUNT
        or not SMTP_SERVER
        or not SMTP_PORT
        or not SMTP_PASSWORD
        or not NOTIFICATION_EMAIL_TO
    ):
        print("One or more required environment variables are missing")
        return 1

    scraper = VintedScraper(VINTED_URL, user_agent="python-httpx/0.29.0")

    try:
        with open("wishlist.json", "r") as f:
            wishlist = json.load(f)
    except FileNotFoundError as e:
        print(e)
        return 1

    with open("foundOffers.json", "a+") as f:
        f.seek(0)
        content = f.read()
        foundOffers = json.loads(content) if content else []

    anErrorOccurred = False
    while True:
        if anErrorOccurred:
            scraper = VintedScraper(VINTED_URL, user_agent="python-httpx/0.29.0")

        try:
            # scraper search filters
            items = scraper.search(
                {
                    "order": "newest_first",
                    "attribute_ids[catalog]": SEARCH_CATEGORY_ID,
                }
            )

            if anErrorOccurred:
                notifyEmail(
                    "Scraper is back online",
                    "All previous errors have been resolved",
                )
                anErrorOccurred = False

            msg = []
            tmpFoundOffers = []
            for item in items:
                if item.price is None:
                    continue

                if item.url in foundOffers:
                    continue

                if item.url is None:
                    continue

                if isTitleInWishlist(str(item.title), item.price, wishlist):
                    tmpFoundOffers.append(item.url)
                    msgContent = (
                        f"{item.title} - {item.price:.2f} {item.currency or ''} "
                        f"{VINTED_URL}{item.url}"
                    )
                    msg.append(msgContent)
                    print(msgContent)

            if len(msg) > 0:
                notifyEmail("Found offers", "\n".join(msg))
                foundOffers.extend(tmpFoundOffers)
                with open("foundOffers.tmp", "w") as f:
                    json.dump(foundOffers, f)

                os.replace("foundOffers.tmp", "foundOffers.json")

            time.sleep(30)

        except Exception as e:  # noqa: BLE001
            msg = f"An error occurred: {e}"
            print(e)
            if not anErrorOccurred:
                notifyEmail("An error occurred", msg)
                anErrorOccurred = True
            time.sleep(30)


if __name__ == "__main__":
    raise SystemExit(main())
