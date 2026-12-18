# Bé Vui Khám Phá 4.0

A Vietnamese educational game for young children. The original 22 games, 40
vehicles, seven free-explore garage groups and the original 3D illustrations
remain. Every game now has three sequential levels, with three missions per level
(198 missions total). A successful mission automatically advances after a short
celebration; the next level is unlocked after three wins. Completed missions
earn stars, a full nine-mission game earns a medal, and progress is stored locally
on the device. Free exploration remains separate from the nine-mission campaign.

## Run
Serve `dist/` from any static web host, or open its `index.html` on a desktop
browser with all sibling files present. For a fully portable single HTML file:

```sh
python3 build_offline.py Be-Vui-Kham-Pha-4.0.html
```

The offline build embeds all seven WebP files and does not fetch fonts. On iOS,
open it in a browser that executes local HTML; some Files/attachment previews
do not execute scripts. Speech synthesis uses the device's Vietnamese voice
when available. Audio is initialized after a trusted user gesture.

## Verification
```sh
node verify_site.cjs
node verify_campaign.cjs
node verify_campaign_ui.cjs
```

The legacy tests remain, plus rule tests for all 198 missions (including incorrect
actions), and an integration test with mocked DOM, clock, storage and pointer
events for auto-advance, level locking, replay, pause/resume, all medals and the
free garage. These are NOT browser rendering or hardware touch/audio tests.
Desktop, phone and tablet layouts use responsive CSS, safe-area insets, and
a dedicated short-landscape layout; verify on Safari iPhone/iPad and Android
Chrome before release to the main branch.
