# Vinted Wishlist Monitor

A script that monitors Vinted listings based on your wishlist and price limits.

## Features

- Email notifications
- Custom aliases and price limits
- Fuzzy title matching

## Configuration

```bash
pip install -r requirements.txt
cp .env.example .env
cp wishlist.example.json wishlist.json
```

### Example wishlist

```json
{
  "Silent Hill 1": {
    "aliases": ["silent hill", "silent hill 1", "sh1"],
    "maxPrice": 100
  }
}
```

Prices are expressed in the currency used by the selected Vinted marketplace.

### ENV

Configure your SMTP server and notification recipient.

```env
SMTP_ACCOUNT=email@gmail.com
SMTP_PASSWORD=your_password
SMTP_SERVER=smtp.gmail.com
SMTP_PORT=465
NOTIFICATION_EMAIL_TO=recipient@example.com
```

Optionally, specify your Vinted marketplace.

```env
VINTED_URL=https://www.vinted.com
```

You can also limit the search to a specific category.

```env
SEARCH_CATEGORY_ID=3026
```

The category ID can be found in the Vinted search URL:

`https://www.vinted.pl/catalog?search_text=silent+hill&catalog[]=`**3026**`&order=newest_first`
