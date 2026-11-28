# Security

Keep API credentials in a local `.env` or server environment. Never include confidential incident logs in public examples, screenshots or evaluation exports. Gemini mode transmits retrieved evidence and the source manifest to Google; offline mode makes no model request.

Before sharing changes, run `python scripts/scan_secrets.py --history` and inspect staged content. The scanner checks common credential patterns and locally configured secrets without printing matches. It is a lightweight safeguard, not a guarantee against every secret format. Provider signatures are omitted from saved public evaluation traces; generated run output is ignored.

For a sensitive security report, use GitHub private vulnerability reporting if enabled, or contact the repository owner privately. Do not post credentials in public issues.
