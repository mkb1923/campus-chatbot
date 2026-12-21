# Browser scripts (Playwright, optional)

These are the scripts used to produce the screenshots and to check the voice and map pages. They are **not** part of the
unit-test run. They need Node.js with Playwright and a server on port 5077 (admin user `admin1`):

```bash
python main.py --web --db /tmp/qa.db --port 5077       # create the admin first with --create-admin admin1
NODE_PATH=$(npm root -g) node tests/browser/screenshots.js <tag> [1920|1440|1280|768|390]
NODE_PATH=$(npm root -g) node tests/browser/map_page.js
NODE_PATH=$(npm root -g) node tests/browser/voice_mock.js     # uses a mocked Speech API
```

The scripts write PNG files to `/tmp/qa/`. The admin login limiter will refuse many logins in a row: restart the server
between viewports. The screenshot script expects the password `correct horse battery`.
