import assert from 'node:assert/strict';
import { env } from 'node:process';
import { chromium } from 'playwright-core';
import { preview } from 'vite';

const browser = await chromium.launch(env.CHROME_PATH ? { executablePath: env.CHROME_PATH } : { channel: 'chrome' });
const server = await preview({ preview: { port: 0, host: '127.0.0.1' } });
try {
  const page = await browser.newPage();
  await page.route('https://**', route => route.abort());
  await page.route('**/api/health', route => route.fulfill({ json: { engine_active: false } }));
  await page.route('**/api/feed', route => route.fulfill({ json: [{
    id: 'test', title: 'GUESS THE MOVE: Back-Rank Mate!', puzzle_mode: true,
    puzzle_fen: '6k1/5ppp/8/8/8/8/4QPPP/5NK1 w - - 0 1',
    caption: 'Find the mate. '.repeat(10), hashtags: ['#chess', '#chesspuzzle', '#backrankmate', '#guessthemove'], moves: [], key_moments: [],
    likes_count: 0, comments_count: 0, bookmarks_count: 0,
  }] }));
  await page.goto(server.resolvedUrls.local[0]);
  await page.getByRole('heading').waitFor();
  for (const [width, height] of [[360, 740], [360, 800], [390, 844], [1440, 900]]) {
    await page.setViewportSize({ width, height });
    const frame = await page.getByTestId('feed-viewport').boundingBox();
    for (const element of await page.locator('header button, h2, [title="Engine Review"], [title="Toggle sound"], [title="Reset to Start"]').all()) {
      const rect = await element.boundingBox();
      assert(rect && rect.x >= frame.x && rect.x + rect.width <= frame.x + frame.width &&
        rect.y >= frame.y && rect.y + rect.height <= frame.y + frame.height,
        `${width}×${height} clips ${await element.getAttribute('title') || await element.innerText()}`);
    }
    const sound = await page.getByTitle('Toggle sound').boundingBox();
    const scrubber = await page.getByRole('slider').boundingBox();
    assert(sound.y + sound.height <= scrubber.y, 'Sidebar overlaps the player');
    await page.getByTitle('Import Game / PGN').click();
    await page.getByTitle('Close import').click();
  }
} finally {
  await browser.close();
  await server.close();
}
