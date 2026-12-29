# HTML email templates

Four responsive emails for Harbour & Pine, a made-up homewares shop. All names, prices and addresses are sample data.

| Email | Desktop | Phone |
| --- | --- | --- |
| Newsletter | <img src="previews/newsletter-desktop.png" width="360" alt="Newsletter, desktop"> | <img src="previews/newsletter-phone.png" width="200" alt="Newsletter, phone"> |
| Order confirmation | <img src="previews/order_confirmation-desktop.png" width="360" alt="Order confirmation, desktop"> | <img src="previews/order_confirmation-phone.png" width="200" alt="Order confirmation, phone"> |
| Abandoned cart | <img src="previews/abandoned_cart-desktop.png" width="360" alt="Abandoned cart, desktop"> | <img src="previews/abandoned_cart-phone.png" width="200" alt="Abandoned cart, phone"> |
| Welcome | <img src="previews/welcome-desktop.png" width="360" alt="Welcome, desktop"> | <img src="previews/welcome-phone.png" width="200" alt="Welcome, phone"> |

## What it shows

- Table layout at 600px with inline styles and a mobile media query
- Buttons with a VML version for Outlook, plus Outlook conditional comments
- Preheader text, alt text, `role="presentation"` and basic dark mode styles
- Shared partials for header, footer, button, product card and line item
- Merge fields with fallbacks, such as `{{first_name|there}}`, HTML escaped on output
- A plain text version of every email

## Build and test

Standard library only. Tested with Python 3.14.

```
python build.py                      # writes dist/*.html, dist/*.txt and placeholder images
python check.py                      # checks the built emails
python -m unittest discover -s tests
python preview.py                    # screenshots, needs Chrome or Edge
```

Use your own data with `python build.py --data path/to/data.json`. A field with no value and no fallback stops the build.

The checker looks for missing alt text and images, unfilled merge fields, size under 102 KB (Gmail clips larger messages), link format, scripts, table roles and widths over 600px. It does not request any link.

## Testing note

Tested: the automated checks and tests above, and screenshots in headless Chrome on Windows at 700px and 390px. The `previews/*-dark.png` images force the dark styles on in Chrome, so they are not how a mail app will render dark mode.

Not tested: Outlook (including the VML buttons), Apple Mail, Gmail, any other mail app, and real sending.

Before sending, host the images and set `image_base` in the data file to their `https://` folder. The default is a relative path for local previews.

## Licence

MIT
