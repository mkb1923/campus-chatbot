# Security and privacy

Report issues privately to the project maintainer. Include a minimal reproduction with synthetic data and the revision. Never include student records, database backups, secrets or active tokens.

Editors are trusted institutional publishers. Host allowlisting limits citation origins. It cannot authenticate a local file or verify that quoted text matches a website. An editor must check authenticity, relevance, language, personal data and instruction-like text. Passage filtering is defense in depth. Extracts are displayed as text and never sent to the optional adviser. Admin previews and demo pages remain separate from public chat.

Parsing uses an isolated process with a seven-second timeout, a 1 MB file cap, up to 500 passages of 1,200 characters, 60 PDF pages and DOCX expansion bounds. Linux adds CPU and address-space limits. This is not an OS sandbox. Configure proxy body limits, process isolation, a restricted filesystem, outbound network policy and malware scanning for organizational use. Do not accept public uploads. The application never downloads cited URLs. Restore only trusted backups under super administrator control.

The inherited admin uses scrypt, server-side session checks, CSRF tokens, lockouts, and permission checks. Deploy with HTTPS, rate limits shared across workers, encrypted storage and database retention rules. Disable text collection unless approved. Local history is readable by other users of the same browser profile. Previously saved quotes may remain after withdrawal. Clear local history on shared devices. Browser voice input may send audio to the browser vendor. Do not dictate personal data.

No external penetration test, dependency advisory audit, native-language certification or institutional data review was performed. The application is unsuitable for personal academic decisions without further integration and review.

## V6 addendum

The Üsküdar profile has no model-generated answer channel. The optional standalone check_sources.py command reads a fixed list of public source URLs from the release catalog, refuses redirects and only stores comparison hashes. It never follows URLs from submitted documents. The regular web and CLI answer paths do not fetch external pages. Legacy public service routes are disabled for this profile.
